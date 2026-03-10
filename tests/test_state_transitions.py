"""
Unit tests for session state transition logic.
"""

import unittest
from src.voice_agent import VoiceAgent, SessionState
from data.loan_data import LoanDataStore


class TestStateTransitions(unittest.TestCase):
    """Test state transition validation and execution."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.data_store = LoanDataStore()
        self.agent = VoiceAgent(self.data_store)
    
    def test_valid_transitions(self):
        """Test that valid state transitions are allowed."""
        # Test INITIALIZING -> GREETING
        self.assertTrue(self.agent.validate_state_transition(
            SessionState.INITIALIZING, SessionState.GREETING))
        
        # Test GREETING -> IDENTITY_VERIFICATION
        self.assertTrue(self.agent.validate_state_transition(
            SessionState.GREETING, SessionState.IDENTITY_VERIFICATION))
        
        # Test IDENTITY_VERIFICATION -> VERIFIED
        self.assertTrue(self.agent.validate_state_transition(
            SessionState.IDENTITY_VERIFICATION, SessionState.VERIFIED))
        
        # Test VERIFIED -> PROVIDING_INFO
        self.assertTrue(self.agent.validate_state_transition(
            SessionState.VERIFIED, SessionState.PROVIDING_INFO))
        
        # Test PROVIDING_INFO -> ANSWERING_QUESTIONS
        self.assertTrue(self.agent.validate_state_transition(
            SessionState.PROVIDING_INFO, SessionState.ANSWERING_QUESTIONS))
        
        # Test ANSWERING_QUESTIONS -> TERMINATING
        self.assertTrue(self.agent.validate_state_transition(
            SessionState.ANSWERING_QUESTIONS, SessionState.TERMINATING))
        
        # Test TERMINATING -> ENDED
        self.assertTrue(self.agent.validate_state_transition(
            SessionState.TERMINATING, SessionState.ENDED))
    
    def test_invalid_transitions(self):
        """Test that invalid state transitions are rejected."""
        # Test INITIALIZING -> VERIFIED (skipping states)
        self.assertFalse(self.agent.validate_state_transition(
            SessionState.INITIALIZING, SessionState.VERIFIED))
        
        # Test GREETING -> PROVIDING_INFO (skipping identity verification)
        self.assertFalse(self.agent.validate_state_transition(
            SessionState.GREETING, SessionState.PROVIDING_INFO))
        
        # Test ENDED -> any state (no transitions from ENDED)
        self.assertFalse(self.agent.validate_state_transition(
            SessionState.ENDED, SessionState.GREETING))
    
    def test_transition_execution(self):
        """Test that state transitions update the context correctly."""
        # Initial state should be INITIALIZING
        self.assertEqual(self.agent.context.state, SessionState.INITIALIZING)
        
        # Transition to GREETING
        result = self.agent.transition_to_state(SessionState.GREETING)
        self.assertTrue(result)
        self.assertEqual(self.agent.context.state, SessionState.GREETING)
        
        # Try invalid transition (should fail and state should remain unchanged)
        result = self.agent.transition_to_state(SessionState.VERIFIED)
        self.assertFalse(result)
        self.assertEqual(self.agent.context.state, SessionState.GREETING)
    
    def test_identity_verification_success(self):
        """Test successful identity verification transitions to VERIFIED."""
        # Set up agent in IDENTITY_VERIFICATION state
        self.agent.context.state = SessionState.IDENTITY_VERIFICATION
        
        # Use a known customer name from dummy data
        import asyncio
        result = asyncio.run(self.agent.verify_identity("John kikomeko"))
        
        self.assertTrue(result)
        self.assertEqual(self.agent.context.state, SessionState.VERIFIED)
        self.assertEqual(self.agent.context.customer_name, "John kikomeko")
        self.assertIsNotNone(self.agent.context.loan_record)
    
    def test_identity_verification_failure(self):
        """Test failed identity verification stays in IDENTITY_VERIFICATION."""
        # Set up agent in IDENTITY_VERIFICATION state
        self.agent.context.state = SessionState.IDENTITY_VERIFICATION
        
        # Use an unknown customer name
        import asyncio
        result = asyncio.run(self.agent.verify_identity("Unknown Customer"))
        
        self.assertFalse(result)
        self.assertEqual(self.agent.context.state, SessionState.IDENTITY_VERIFICATION)
        self.assertEqual(self.agent.context.verification_attempts, 1)


if __name__ == '__main__':
    unittest.main()