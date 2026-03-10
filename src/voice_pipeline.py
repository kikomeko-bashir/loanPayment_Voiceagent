"""
Voice Pipeline Module

This module contains the VoicePipeline class that manages the STT → LLM → TTS pipeline
for processing voice interactions in the loan reminder agent.
"""

import asyncio
import logging
import datetime
from typing import Optional, Any
from dataclasses import dataclass

logger = logging.getLogger(__name__)


class STTError(Exception):
    """Exception raised when STT service fails to process audio."""
    pass


class TTSError(Exception):
    """Exception raised when TTS service fails to generate speech."""
    pass


class LLMError(Exception):
    """Exception raised when LLM service fails to generate response."""
    pass


class VoicePipeline:
    """Manages the STT → LLM → TTS pipeline."""
    
    def __init__(self, stt_service, llm_service, tts_service):
        """Initialize pipeline with LiveKit services.
        
        Args:
            stt_service: Speech-to-Text service instance
            llm_service: Large Language Model service instance  
            tts_service: Text-to-Speech service instance
        """
        self.stt_service = stt_service
        self.llm_service = llm_service
        self.tts_service = tts_service
        self._current_tts_task: Optional[asyncio.Task] = None
        self._is_speaking = False
        self.session_id: Optional[str] = None
        
        logger.info("Voice pipeline initialized with STT, LLM, and TTS services")
    
    def set_session_id(self, session_id: str) -> None:
        """Set the session ID for error logging.
        
        Args:
            session_id: Unique identifier for the current session
        """
        self.session_id = session_id
    
    async def process_audio(self, audio_stream) -> str:
        """Convert audio to text via STT.
        
        Args:
            audio_stream: Audio input stream from customer
            
        Returns:
            str: Transcribed text from the audio
            
        Raises:
            STTError: If STT service fails to process audio
        """
        try:
            logger.debug("Processing audio through STT service")
            
            # Convert audio stream to text using STT service
            if hasattr(self.stt_service, 'transcribe'):
                text = await self.stt_service.transcribe(audio_stream)
            else:
                # Fallback for different STT service interfaces
                text = await self.stt_service.process(audio_stream)
            
            if not text or not text.strip():
                logger.warning("STT service returned empty text")
                return ""
            
            logger.info(f"STT transcription: {text[:100]}...")
            return text.strip()
            
        except Exception as e:
            # Log error with timestamp and session ID for debugging
            timestamp = datetime.datetime.now().isoformat()
            session_id = getattr(self, 'session_id', 'unknown')
            logger.error(f"[{timestamp}] STT Error - Session: {session_id}, Error: {str(e)}")
            
            # Raise custom STT error for handling by voice agent
            raise STTError(f"STT service failed: {str(e)}") from e
    
    async def generate_response(self, user_input: str, context) -> str:
        """Generate response via LLM with conversation context.
        
        Args:
            user_input: Text input from STT processing
            context: ConversationContext containing session state and history
            
        Returns:
            str: Generated response text for TTS conversion
            
        Raises:
            LLMError: If LLM service fails to generate response
        """
        try:
            logger.debug(f"Generating LLM response for input: {user_input[:50]}...")
            
            # Build context for LLM
            llm_context = self._build_llm_context(user_input, context)
            
            # Generate response using LLM service
            if hasattr(self.llm_service, 'generate'):
                response = await self.llm_service.generate(llm_context)
            else:
                # Fallback for different LLM service interfaces
                response = await self.llm_service.process(llm_context)
            
            if not response or not response.strip():
                logger.warning("LLM service returned empty response")
                return "I'm sorry, I'm having trouble processing your request."
            
            logger.info(f"LLM response generated: {response[:100]}...")
            return response.strip()
            
        except Exception as e:
            # Log error with timestamp and session ID
            timestamp = datetime.datetime.now().isoformat()
            session_id = getattr(self, 'session_id', 'unknown')
            logger.error(f"[{timestamp}] LLM Error - Session: {session_id}, Error: {str(e)}")
            
            # Raise custom LLM error for handling by voice agent
            raise LLMError(f"LLM service failed: {str(e)}") from e
    
    async def synthesize_speech(self, text: str):
        """Convert text to speech via TTS.
        
        Args:
            text: Response text to convert to audio
            
        Returns:
            Audio stream for playback to customer
            
        Raises:
            TTSError: If TTS service fails to synthesize speech after retry
        """
        retry_count = 0
        max_retries = 1  # Single retry attempt as per requirement 9.2
        
        while retry_count <= max_retries:
            try:
                logger.debug(f"Synthesizing speech for text: {text[:50]}... (attempt {retry_count + 1})")
                
                self._is_speaking = True
                
                # Create TTS task for cancellation support
                async def _synthesize():
                    try:
                        if hasattr(self.tts_service, 'synthesize'):
                            audio_stream = await self.tts_service.synthesize(text)
                        else:
                            # Fallback for different TTS service interfaces
                            audio_stream = await self.tts_service.process(text)
                        return audio_stream
                    finally:
                        self._is_speaking = False
                
                self._current_tts_task = asyncio.create_task(_synthesize())
                audio_stream = await self._current_tts_task
                
                logger.info("TTS synthesis completed successfully")
                return audio_stream
                
            except asyncio.CancelledError:
                logger.info("TTS synthesis cancelled due to interruption")
                self._is_speaking = False
                raise
            except Exception as e:
                # Log error with timestamp and session ID
                timestamp = datetime.datetime.now().isoformat()
                session_id = getattr(self, 'session_id', 'unknown')
                logger.error(f"[{timestamp}] TTS Error - Session: {session_id}, Attempt: {retry_count + 1}, Error: {str(e)}")
                
                self._is_speaking = False
                
                if retry_count < max_retries:
                    # Attempt single retry (Requirement 9.2)
                    retry_count += 1
                    logger.info(f"Retrying TTS synthesis (attempt {retry_count + 1})")
                    continue
                else:
                    # Max retries reached, raise TTSError
                    raise TTSError(f"TTS service failed after {max_retries + 1} attempts: {str(e)}") from e
    
    def cancel_current_speech(self) -> None:
        """Cancel ongoing TTS output for interruption handling."""
        if self._current_tts_task and not self._current_tts_task.done():
            logger.info("Cancelling current TTS output due to interruption")
            self._current_tts_task.cancel()
            self._is_speaking = False
        else:
            logger.debug("No active TTS output to cancel")
    
    def is_speaking(self) -> bool:
        """Check if agent is currently outputting speech."""
        return self._is_speaking
    
    def _build_llm_context(self, user_input: str, context) -> dict:
            """Build structured context for LLM processing as specified in design.

            Args:
                user_input: Current user input text
                context: ConversationContext with session state and history

            Returns:
                dict: Structured context for LLM processing matching design specification
            """
            llm_context = {
                "system_prompt": self._get_system_prompt(),
                "conversation_history": context.conversation_history.copy(),
                "customer_data": None,
                "current_state": context.state.value,
                "available_actions": self._get_available_actions(context)
            }

            # Include customer data only when verified (Requirements 3.5)
            if context.loan_record and context.state.value in ['verified', 'providing_info', 'answering_questions']:
                llm_context["customer_data"] = {
                    "name": context.customer_name,
                    "loan": {
                        "original_amount": float(context.loan_record.original_amount),
                        "current_balance": float(context.loan_record.current_balance),
                        "next_due_date": context.loan_record.next_due_date.strftime("%B %d, %Y"),
                        "payment_status": context.loan_record.payment_status.value
                    }
                }

            # Add current input to conversation history with proper role labels
            llm_context["conversation_history"].append({
                "role": "user",
                "content": user_input
            })

            return llm_context

    
    def _get_system_prompt(self) -> str:
        """Get the system prompt for the LLM."""
        return """You are a helpful and professional loan reminder agent. Your role is to:

1. Greet customers warmly and professionally
2. Verify customer identity by asking for their name
3. Provide loan status information including balance, due date, and payment status
4. Answer questions about loan details clearly and accurately
5. Handle requests to end the conversation gracefully

Guidelines:
- Use natural, conversational language
- Be empathetic and understanding
- Keep responses concise but complete
- If you don't have information, acknowledge limitations politely
- Always confirm customer identity before sharing loan details
- Offer to help with additional questions before ending conversations

Remember: You can only provide information about the customer's own loan after verifying their identity."""
    def _get_available_actions(self, context) -> list:
        """Determine available actions based on current session state.

        Args:
            context: ConversationContext with current state

        Returns:
            list: Available actions for the current state
        """
        # Use the SessionState enum from the context object to avoid import issues
        state_value = context.state.value
        
        state_actions = {
            "initializing": ["initialize_session"],
            "greeting": ["greet_customer", "request_identity"],
            "identity_verification": ["verify_identity", "request_retry", "end_session"],
            "verified": ["provide_loan_status"],
            "providing_info": ["deliver_balance", "deliver_due_date", "deliver_status", "offer_questions"],
            "answering_questions": ["provide_balance", "provide_due_date", "provide_status", "provide_original_amount", "handle_out_of_scope", "end_session"],
            "terminating": ["confirm_termination", "cleanup_resources"],
            "ended": []
        }

        return state_actions.get(state_value, ["end_session"])


class InterruptionHandler:
    """Detects and manages customer interruptions."""
    
    def __init__(self, pipeline: VoicePipeline):
        """Initialize with reference to voice pipeline.
        
        Args:
            pipeline: VoicePipeline instance for interruption control
        """
        self.pipeline = pipeline
        self._speech_detected = False
        
        logger.info("Interruption handler initialized")
    
    def on_speech_detected(self) -> None:
        """Called when customer starts speaking."""
        logger.debug("Customer speech detected")
        self._speech_detected = True
        
        # If agent is currently speaking, handle interruption
        if self.is_agent_speaking():
            asyncio.create_task(self.handle_interruption())
    
    def is_agent_speaking(self) -> bool:
        """Check if agent is currently outputting speech.
        
        Returns:
            bool: True if agent is speaking, False otherwise
        """
        return self.pipeline.is_speaking()
    
    async def handle_interruption(self) -> None:
        """Cancel TTS and prepare for new input.
        
        This method stops the current agent speech output and prepares
        the system to process the customer's interrupting input.
        """
        logger.info("Handling customer interruption")
        
        # Cancel current TTS output
        self.pipeline.cancel_current_speech()
        
        # Reset speech detection flag
        self._speech_detected = False
        
        logger.info("Interruption handled - ready for customer input")
    
    def reset_speech_detection(self) -> None:
        """Reset the speech detection flag."""
        self._speech_detected = False