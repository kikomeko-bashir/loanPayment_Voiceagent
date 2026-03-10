"""
Unit tests for voice pipeline functionality.
"""

import unittest
from unittest.mock import Mock, AsyncMock, patch
import asyncio

from src.voice_pipeline import VoicePipeline, InterruptionHandler
from src.voice_agent import ConversationContext, SessionState
from data.loan_data import LoanRecord, PaymentStatus
from decimal import Decimal
from datetime import date


class TestVoicePipeline(unittest.TestCase):
    """Test cases for VoicePipeline functionality."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.mock_stt = AsyncMock()
        self.mock_llm = AsyncMock()
        self.mock_tts = AsyncMock()
        self.pipeline = VoicePipeline(self.mock_stt, self.mock_llm, self.mock_tts)
    
    def test_pipeline_initialization(self):
        """Test that pipeline initializes with correct services."""
        self.assertEqual(self.pipeline.stt_service, self.mock_stt)
        self.assertEqual(self.pipeline.llm_service, self.mock_llm)
        self.assertEqual(self.pipeline.tts_service, self.mock_tts)
        self.assertFalse(self.pipeline.is_speaking())
    
    def test_process_audio_success(self):
        """Test successful audio processing through STT."""
        # Setup
        audio_data = b"mock audio data"
        expected_text = "Hello, this is a test"
        self.mock_stt.transcribe = AsyncMock(return_value=expected_text)
        
        # Execute
        async def run_test():
            result = await self.pipeline.process_audio(audio_data)
            self.assertEqual(result, expected_text)
            self.mock_stt.transcribe.assert_called_once_with(audio_data)
        
        asyncio.run(run_test())
    
    def test_process_audio_empty_result(self):
        """Test handling of empty STT result."""
        # Setup
        audio_data = b"mock audio data"
        self.mock_stt.transcribe = AsyncMock(return_value="   ")  # Empty/whitespace
        
        # Execute
        async def run_test():
            result = await self.pipeline.process_audio(audio_data)
            self.assertEqual(result, "")
        
        asyncio.run(run_test())
    
    def test_process_audio_stt_failure(self):
        """Test handling of STT service failure."""
        # Setup
        audio_data = b"mock audio data"
        self.mock_stt.transcribe = AsyncMock(side_effect=Exception("STT failed"))
        
        # Execute
        async def run_test():
            with self.assertRaises(Exception) as context:
                await self.pipeline.process_audio(audio_data)
            self.assertIn("STT service failed", str(context.exception))
        
        asyncio.run(run_test())
    
    def test_generate_response_success(self):
        """Test successful response generation through LLM."""
        # Setup
        user_input = "What is my loan balance?"
        context = ConversationContext(state=SessionState.VERIFIED)
        context.customer_name = "John Smith"
        context.loan_record = LoanRecord(
            customer_name="John Smith",
            original_amount=Decimal("25000.00"),
            current_balance=Decimal("18500.00"),
            next_due_date=date(2024, 2, 15),
            payment_status=PaymentStatus.CURRENT
        )
        
        expected_response = "Your current loan balance is $18,500.00"
        self.mock_llm.generate = AsyncMock(return_value=expected_response)
        
        # Execute
        async def run_test():
            result = await self.pipeline.generate_response(user_input, context)
            self.assertEqual(result, expected_response)
            self.mock_llm.generate.assert_called_once()
        
        asyncio.run(run_test())
    
    def test_generate_response_llm_failure(self):
        """Test handling of LLM service failure."""
        # Setup
        user_input = "What is my loan balance?"
        context = ConversationContext(state=SessionState.VERIFIED)
        self.mock_llm.generate = AsyncMock(side_effect=Exception("LLM failed"))
        
        # Execute
        async def run_test():
            with self.assertRaises(Exception) as context_ex:
                await self.pipeline.generate_response(user_input, context)
            self.assertIn("LLM service failed", str(context_ex.exception))
        
        asyncio.run(run_test())
    
    def test_synthesize_speech_success(self):
        """Test successful speech synthesis through TTS."""
        # Setup
        response_text = "Your current loan balance is $18,500.00"
        mock_audio = Mock()
        self.mock_tts.synthesize = AsyncMock(return_value=mock_audio)
        
        # Execute
        async def run_test():
            result = await self.pipeline.synthesize_speech(response_text)
            self.assertEqual(result, mock_audio)
            self.mock_tts.synthesize.assert_called_once_with(response_text)
        
        asyncio.run(run_test())
    
    def test_synthesize_speech_tts_failure(self):
        """Test handling of TTS service failure."""
        # Setup
        response_text = "Your current loan balance is $18,500.00"
        self.mock_tts.synthesize = AsyncMock(side_effect=Exception("TTS failed"))
        
        # Execute
        async def run_test():
            with self.assertRaises(Exception) as context:
                await self.pipeline.synthesize_speech(response_text)
            self.assertIn("TTS service failed", str(context.exception))
        
        asyncio.run(run_test())
    
    def test_cancel_current_speech(self):
        """Test cancellation of ongoing TTS output."""
        # Setup - create a mock task
        mock_task = Mock()
        mock_task.done.return_value = False
        mock_task.cancel = Mock()
        self.pipeline._current_tts_task = mock_task
        self.pipeline._is_speaking = True
        
        # Execute
        self.pipeline.cancel_current_speech()
        
        # Verify
        mock_task.cancel.assert_called_once()
        self.assertFalse(self.pipeline.is_speaking())
    
    def test_cancel_current_speech_no_active_task(self):
        """Test cancellation when no TTS is active."""
        # Setup - no active task
        self.pipeline._current_tts_task = None
        self.pipeline._is_speaking = False
        
        # Execute (should not raise exception)
        self.pipeline.cancel_current_speech()
        
        # Verify no change in state
        self.assertFalse(self.pipeline.is_speaking())
    
    def test_build_llm_context_with_loan_data(self):
        """Test LLM context building with customer loan data."""
        # Setup
        user_input = "What is my balance?"
        context = ConversationContext(state=SessionState.VERIFIED)
        context.customer_name = "John Smith"
        context.loan_record = LoanRecord(
            customer_name="John Smith",
            original_amount=Decimal("25000.00"),
            current_balance=Decimal("18500.00"),
            next_due_date=date(2024, 2, 15),
            payment_status=PaymentStatus.CURRENT
        )
        context.conversation_history = [
            {"role": "assistant", "content": "Hello, I'm your loan agent"},
            {"role": "user", "content": "Hi, my name is John Smith"}
        ]
        
        # Execute
        llm_context = self.pipeline._build_llm_context(user_input, context)
        
        # Verify context structure matches design specification
        self.assertIn("system_prompt", llm_context)
        self.assertIn("conversation_history", llm_context)
        self.assertIn("customer_data", llm_context)
        self.assertIn("current_state", llm_context)
        self.assertIn("available_actions", llm_context)
        
        # Check customer data structure
        customer_data = llm_context["customer_data"]
        self.assertEqual(customer_data["name"], "John Smith")
        self.assertEqual(customer_data["loan"]["original_amount"], 25000.00)
        self.assertEqual(customer_data["loan"]["current_balance"], 18500.00)
        self.assertEqual(customer_data["loan"]["next_due_date"], "February 15, 2024")
        self.assertEqual(customer_data["loan"]["payment_status"], "current")
        
        # Check conversation history formatting with role labels
        self.assertEqual(len(llm_context["conversation_history"]), 3)
        self.assertEqual(llm_context["conversation_history"][-1]["role"], "user")
        self.assertEqual(llm_context["conversation_history"][-1]["content"], user_input)
        
        # Check current state
        self.assertEqual(llm_context["current_state"], "verified")
        
        # Check available actions for verified state
        self.assertIsInstance(llm_context["available_actions"], list)
        self.assertIn("provide_loan_status", llm_context["available_actions"])
    
    def test_build_llm_context_without_loan_data(self):
        """Test LLM context building without customer loan data."""
        # Setup
        user_input = "Hello"
        context = ConversationContext(state=SessionState.GREETING)
        
        # Execute
        llm_context = self.pipeline._build_llm_context(user_input, context)
        
        # Verify context structure matches design specification
        self.assertIn("system_prompt", llm_context)
        self.assertIn("conversation_history", llm_context)
        self.assertIn("customer_data", llm_context)
        self.assertIn("current_state", llm_context)
        self.assertIn("available_actions", llm_context)
        
        # Verify customer data is None when not verified
        self.assertIsNone(llm_context["customer_data"])
        
        # Check current state
        self.assertEqual(llm_context["current_state"], "greeting")
        
        # Check available actions for greeting state
        self.assertIsInstance(llm_context["available_actions"], list)
        self.assertIn("greet_customer", llm_context["available_actions"])
        self.assertIn("request_identity", llm_context["available_actions"])

    def test_customer_data_inclusion_only_when_verified(self):
        """Test customer data inclusion only when verified (Requirements 3.5)."""
        user_input = "Hello"
        
        # Test unverified states - should not include customer data
        unverified_states = [
            SessionState.INITIALIZING,
            SessionState.GREETING,
            SessionState.IDENTITY_VERIFICATION
        ]
        
        for state in unverified_states:
            with self.subTest(state=state):
                context = ConversationContext(state=state)
                context.customer_name = "John Smith"
                context.loan_record = LoanRecord(
                    customer_name="John Smith",
                    original_amount=Decimal("25000.00"),
                    current_balance=Decimal("18500.00"),
                    next_due_date=date(2024, 2, 15),
                    payment_status=PaymentStatus.CURRENT
                )
                
                llm_context = self.pipeline._build_llm_context(user_input, context)
                self.assertIsNone(llm_context["customer_data"], 
                                f"Customer data should be None for state {state.value}")
        
        # Test verified states - should include customer data
        verified_states = [
            SessionState.VERIFIED,
            SessionState.PROVIDING_INFO,
            SessionState.ANSWERING_QUESTIONS
        ]
        
        for state in verified_states:
            with self.subTest(state=state):
                context = ConversationContext(state=state)
                context.customer_name = "John Smith"
                context.loan_record = LoanRecord(
                    customer_name="John Smith",
                    original_amount=Decimal("25000.00"),
                    current_balance=Decimal("18500.00"),
                    next_due_date=date(2024, 2, 15),
                    payment_status=PaymentStatus.CURRENT
                )
                
                llm_context = self.pipeline._build_llm_context(user_input, context)
                self.assertIsNotNone(llm_context["customer_data"], 
                                   f"Customer data should be present for state {state.value}")

    def test_conversation_history_formatting(self):
        """Test conversation history formatting with role labels."""
        user_input = "What is my balance?"
        context = ConversationContext(state=SessionState.VERIFIED)
        context.conversation_history = [
            {"role": "assistant", "content": "Hello, I'm your loan reminder agent"},
            {"role": "user", "content": "Hi, my name is John Smith"},
            {"role": "assistant", "content": "Thank you, John. Let me verify your identity"}
        ]
        
        llm_context = self.pipeline._build_llm_context(user_input, context)
        
        # Check that conversation history is properly formatted
        history = llm_context["conversation_history"]
        self.assertEqual(len(history), 4)  # Original 3 + new user input
        
        # Check role labels are preserved
        self.assertEqual(history[0]["role"], "assistant")
        self.assertEqual(history[1]["role"], "user")
        self.assertEqual(history[2]["role"], "assistant")
        
        # Check new user input is added with correct role
        self.assertEqual(history[3]["role"], "user")
        self.assertEqual(history[3]["content"], user_input)

    def test_system_prompt_content(self):
        """Test system prompt content."""
        user_input = "Hello"
        context = ConversationContext(state=SessionState.GREETING)
        
        llm_context = self.pipeline._build_llm_context(user_input, context)
        
        system_prompt = llm_context["system_prompt"]
        self.assertIsInstance(system_prompt, str)
        self.assertGreater(len(system_prompt), 0)
        
        # Check key elements are present in system prompt
        self.assertIn("loan reminder agent", system_prompt.lower())
        self.assertIn("verify", system_prompt.lower())
        self.assertIn("identity", system_prompt.lower())
        self.assertIn("loan status", system_prompt.lower())
        self.assertIn("conversational", system_prompt.lower())

    def test_available_actions_for_different_states(self):
        """Test available actions are correct for different session states."""
        user_input = "Hello"
        
        # Test different states and their expected actions
        state_action_tests = [
            (SessionState.INITIALIZING, ["initialize_session"]),
            (SessionState.GREETING, ["greet_customer", "request_identity"]),
            (SessionState.IDENTITY_VERIFICATION, ["verify_identity", "request_retry", "end_session"]),
            (SessionState.VERIFIED, ["provide_loan_status"]),
            (SessionState.PROVIDING_INFO, ["deliver_balance", "deliver_due_date", "deliver_status", "offer_questions"]),
            (SessionState.ANSWERING_QUESTIONS, ["provide_balance", "provide_due_date", "provide_status", "provide_original_amount", "handle_out_of_scope", "end_session"]),
            (SessionState.TERMINATING, ["confirm_termination", "cleanup_resources"]),
            (SessionState.ENDED, [])
        ]
        
        for state, expected_actions in state_action_tests:
            with self.subTest(state=state):
                context = ConversationContext(state=state)
                llm_context = self.pipeline._build_llm_context(user_input, context)
                
                available_actions = llm_context["available_actions"]
                self.assertIsInstance(available_actions, list)
                
                for action in expected_actions:
                    self.assertIn(action, available_actions, 
                                f"Action '{action}' should be available for state {state.value}")

    def test_customer_data_inclusion_only_when_verified(self):
        """Test customer data inclusion only when verified (Requirements 3.5)."""
        user_input = "Hello"

        # Test unverified states - should not include customer data
        unverified_states = [
            SessionState.INITIALIZING,
            SessionState.GREETING,
            SessionState.IDENTITY_VERIFICATION
        ]

        for state in unverified_states:
            with self.subTest(state=state):
                context = ConversationContext(state=state)
                context.customer_name = "John Smith"
                context.loan_record = LoanRecord(
                    customer_name="John Smith",
                    original_amount=Decimal("25000.00"),
                    current_balance=Decimal("18500.00"),
                    next_due_date=date(2024, 2, 15),
                    payment_status=PaymentStatus.CURRENT
                )

                llm_context = self.pipeline._build_llm_context(user_input, context)
                self.assertIsNone(llm_context["customer_data"],
                                f"Customer data should be None for state {state.value}")

        # Test verified states - should include customer data
        verified_states = [
            SessionState.VERIFIED,
            SessionState.PROVIDING_INFO,
            SessionState.ANSWERING_QUESTIONS
        ]

        for state in verified_states:
            with self.subTest(state=state):
                context = ConversationContext(state=state)
                context.customer_name = "John Smith"
                context.loan_record = LoanRecord(
                    customer_name="John Smith",
                    original_amount=Decimal("25000.00"),
                    current_balance=Decimal("18500.00"),
                    next_due_date=date(2024, 2, 15),
                    payment_status=PaymentStatus.CURRENT
                )

                llm_context = self.pipeline._build_llm_context(user_input, context)
                self.assertIsNotNone(llm_context["customer_data"],
                                   f"Customer data should be present for state {state.value}")

    def test_conversation_history_formatting(self):
        """Test conversation history formatting with role labels."""
        user_input = "What is my balance?"
        context = ConversationContext(state=SessionState.VERIFIED)
        context.conversation_history = [
            {"role": "assistant", "content": "Hello, I'm your loan reminder agent"},
            {"role": "user", "content": "Hi, my name is John Smith"},
            {"role": "assistant", "content": "Thank you, John. Let me verify your identity"}
        ]

        llm_context = self.pipeline._build_llm_context(user_input, context)

        # Check that conversation history is properly formatted
        history = llm_context["conversation_history"]
        self.assertEqual(len(history), 4)  # Original 3 + new user input

        # Check role labels are preserved
        self.assertEqual(history[0]["role"], "assistant")
        self.assertEqual(history[1]["role"], "user")
        self.assertEqual(history[2]["role"], "assistant")

        # Check new user input is added with correct role
        self.assertEqual(history[3]["role"], "user")
        self.assertEqual(history[3]["content"], user_input)

    def test_system_prompt_content(self):
        """Test system prompt content."""
        user_input = "Hello"
        context = ConversationContext(state=SessionState.GREETING)

        llm_context = self.pipeline._build_llm_context(user_input, context)

        system_prompt = llm_context["system_prompt"]
        self.assertIsInstance(system_prompt, str)
        self.assertGreater(len(system_prompt), 0)

        # Check key elements are present in system prompt
        self.assertIn("loan reminder agent", system_prompt.lower())
        self.assertIn("verify", system_prompt.lower())
        self.assertIn("identity", system_prompt.lower())
        self.assertIn("loan status", system_prompt.lower())
        self.assertIn("conversational", system_prompt.lower())

    def test_available_actions_for_different_states(self):
        """Test available actions are correct for different session states."""
        user_input = "Hello"

        # Test different states and their expected actions
        state_action_tests = [
            (SessionState.INITIALIZING, ["initialize_session"]),
            (SessionState.GREETING, ["greet_customer", "request_identity"]),
            (SessionState.IDENTITY_VERIFICATION, ["verify_identity", "request_retry", "end_session"]),
            (SessionState.VERIFIED, ["provide_loan_status"]),
            (SessionState.PROVIDING_INFO, ["deliver_balance", "deliver_due_date", "deliver_status", "offer_questions"]),
            (SessionState.ANSWERING_QUESTIONS, ["provide_balance", "provide_due_date", "provide_status", "provide_original_amount", "handle_out_of_scope", "end_session"]),
            (SessionState.TERMINATING, ["confirm_termination", "cleanup_resources"]),
            (SessionState.ENDED, [])
        ]

        for state, expected_actions in state_action_tests:
            with self.subTest(state=state):
                context = ConversationContext(state=state)
                llm_context = self.pipeline._build_llm_context(user_input, context)

                available_actions = llm_context["available_actions"]
                self.assertIsInstance(available_actions, list)

                for action in expected_actions:
                    self.assertIn(action, available_actions,
                                f"Action '{action}' should be available for state {state.value}")



class TestInterruptionHandler(unittest.TestCase):
    """Test cases for InterruptionHandler functionality."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.mock_stt = AsyncMock()
        self.mock_llm = AsyncMock()
        self.mock_tts = AsyncMock()
        self.pipeline = VoicePipeline(self.mock_stt, self.mock_llm, self.mock_tts)
        self.handler = InterruptionHandler(self.pipeline)
    
    def test_handler_initialization(self):
        """Test that handler initializes correctly."""
        self.assertEqual(self.handler.pipeline, self.pipeline)
        self.assertFalse(self.handler._speech_detected)
    
    def test_on_speech_detected_no_agent_speaking(self):
        """Test speech detection when agent is not speaking."""
        # Setup - agent not speaking
        self.pipeline._is_speaking = False
        
        # Execute
        self.handler.on_speech_detected()
        
        # Verify
        self.assertTrue(self.handler._speech_detected)
    
    def test_on_speech_detected_agent_speaking(self):
        """Test speech detection when agent is speaking (interruption)."""
        # Setup - agent is speaking
        self.pipeline._is_speaking = True
        mock_task = Mock()
        mock_task.done.return_value = False
        self.pipeline._current_tts_task = mock_task
        
        # Mock asyncio.create_task to avoid event loop issues in tests
        with patch('asyncio.create_task') as mock_create_task:
            # Execute
            self.handler.on_speech_detected()
            
            # Verify speech was detected
            self.assertTrue(self.handler._speech_detected)
            # Verify that create_task was called to handle interruption
            mock_create_task.assert_called_once()
    
    def test_is_agent_speaking(self):
        """Test agent speaking status check."""
        # Test when not speaking
        self.pipeline._is_speaking = False
        self.assertFalse(self.handler.is_agent_speaking())
        
        # Test when speaking
        self.pipeline._is_speaking = True
        self.assertTrue(self.handler.is_agent_speaking())
    
    def test_handle_interruption(self):
        """Test interruption handling."""
        # Setup
        self.pipeline._is_speaking = True
        self.handler._speech_detected = True
        mock_task = Mock()
        mock_task.done.return_value = False
        mock_task.cancel = Mock()
        self.pipeline._current_tts_task = mock_task
        
        # Execute
        async def run_test():
            await self.handler.handle_interruption()
            
            # Verify interruption was handled
            mock_task.cancel.assert_called_once()
            self.assertFalse(self.handler._speech_detected)
        
        asyncio.run(run_test())
    
    def test_reset_speech_detection(self):
        """Test resetting speech detection flag."""
        # Setup
        self.handler._speech_detected = True
        
        # Execute
        self.handler.reset_speech_detection()
        
        # Verify
        self.assertFalse(self.handler._speech_detected)


if __name__ == '__main__':
    unittest.main()