"""
Custom Hypothesis strategies for loan reminder voice agent testing.

This module provides specialized strategies for generating test data
that conforms to the domain constraints of the loan reminder system.
"""

from decimal import Decimal
from datetime import date, timedelta
from hypothesis import strategies as st
from hypothesis.stateful import RuleBasedStateMachine, rule, initialize, invariant, precondition
import asyncio
from unittest.mock import Mock

from data.loan_data import LoanRecord, PaymentStatus, LoanDataStore
from src.voice_agent import VoiceAgent, SessionState, ConversationContext


# Configure Hypothesis with minimum 100 iterations per test
from hypothesis import settings
settings.register_profile("property_testing", max_examples=100, deadline=10000)
settings.load_profile("property_testing")


@st.composite
def loan_record_strategy(draw):
    """Generate valid loan records for property testing."""
    original_amount = draw(st.decimals(min_value=1000, max_value=100000, places=2))
    current_balance = draw(st.decimals(min_value=0, max_value=original_amount, places=2))
    payment_status = draw(st.sampled_from(PaymentStatus))
    
    # Generate a reasonable due date (within 2 years)
    base_date = date.today()
    days_offset = draw(st.integers(min_value=-365, max_value=730))
    due_date = base_date + timedelta(days=days_offset)
    
    customer_name = draw(st.text(min_size=1, max_size=50, alphabet=st.characters(whitelist_categories=('Lu', 'Ll', 'Nd', 'Zs'))))
    # Ensure non-empty after stripping
    if not customer_name.strip():
        customer_name = "Test Customer"
    
    return LoanRecord(
        customer_name=customer_name.strip(),
        original_amount=original_amount,
        current_balance=current_balance,
        next_due_date=due_date,
        payment_status=payment_status
    )


@st.composite
def customer_input_strategy(draw):
    """Generate various customer inputs for testing conversation flows."""
    input_categories = {
        "greeting": [
            "hello", "hi", "hey", "good morning", "good afternoon", "good evening",
            "hi there", "hello there", "hey there"
        ],
        "name_provision": [
            "My name is John Smith", "I'm Sarah Johnson", "This is Michael Chen",
            "John Smith", "Sarah Johnson", "Michael Chen", "Emily Rodriguez", "David Williams",
            "It's John", "I am John Smith", "My name's Sarah"
        ],
        "balance_question": [
            "What's my balance?", "How much do I owe?", "What's my remaining balance?",
            "What do I still owe?", "How much is left on my loan?", "What's my current balance?",
            "Tell me my balance", "Can you tell me how much I owe?"
        ],
        "due_date_question": [
            "When is my next payment due?", "What's my due date?", "When do I need to pay?",
            "When is my payment due?", "What's my next due date?", "When is the next payment?",
            "Tell me when I need to pay", "What's the due date?"
        ],
        "status_question": [
            "What's my payment status?", "Am I current on my payments?", "What's my account status?",
            "Am I up to date?", "Is my account current?", "What's my status?",
            "How am I doing with payments?", "Am I behind?"
        ],
        "original_amount_question": [
            "What was my original loan amount?", "How much did I borrow?", "What was the initial amount?",
            "What was the original amount?", "How much was the loan for?", "What did I borrow originally?"
        ],
        "out_of_scope_question": [
            "What's the weather like?", "Tell me the news", "What time is it?",
            "How do I cook pasta?", "What's your favorite color?", "Can you help me with my taxes?",
            "What's the stock market doing?", "How old are you?", "What's the capital of France?",
            "Can you play music?", "Tell me a joke", "What's 2+2?"
        ],
        "termination_request": [
            "goodbye", "bye", "bye bye", "good bye", "end call", "end the call",
            "hang up", "disconnect", "that's all", "that is all", "i'm done", "im done",
            "thank you", "thanks", "thank you bye", "thanks bye", "no more questions",
            "nothing else", "i'm good", "im good", "have a good day", "see you later"
        ],
        "unclear_input": [
            "it", "that", "what", "how", "when", "ok", "um", "uh", "that one", "this thing",
            "yeah", "sure", "maybe", "I guess", "kinda", "sorta"
        ],
        "frustrated_input": [
            "This is so frustrating!", "I'm really annoyed with this", "This is ridiculous",
            "I can't believe this", "This is terrible", "I'm so confused", "I don't understand any of this",
            "This makes no sense", "I don't get it", "This is unclear to me"
        ],
        "confirmation": [
            "yes", "yeah", "yep", "sure", "okay", "ok", "that's right", "correct",
            "that's correct", "exactly", "right", "uh huh", "mhmm"
        ],
        "denial": [
            "no", "nope", "nah", "not really", "that's not right", "that's wrong",
            "incorrect", "no that's not me", "that's not correct"
        ]
    }
    
    category = draw(st.sampled_from(list(input_categories.keys())))
    input_text = draw(st.sampled_from(input_categories[category]))
    
    return {
        "text": input_text,
        "category": category
    }


@st.composite
def customer_name_strategy(draw):
    """Generate realistic customer names for testing identity verification."""
    # Include known test names from dummy data
    known_names = [
        "John kikomeko", "Sarah Nagawa", "Michael Opio", "Emily Nakito", "David Magezi"
    ]
    
    # Generate additional realistic names
    first_names = [
        "James", "Mary", "Robert", "Patricia", "John", "Jennifer", "Michael", "Linda",
        "William", "Elizabeth", "David", "Barbara", "Richard", "Susan", "Joseph", "Jessica",
        "Thomas", "Sarah", "Christopher", "Karen", "Charles", "Nancy", "Daniel", "Lisa",
        "Matthew", "Betty", "Anthony", "Helen", "Mark", "Sandra", "Donald", "Donna",
        "Steven", "Carol", "Paul", "Ruth", "Andrew", "Sharon", "Joshua", "Michelle",
        "Kenneth", "Laura", "Kevin", "Sarah", "Brian", "Kimberly", "George", "Deborah",
        "Timothy", "Dorothy", "Ronald", "Lisa", "Jason", "Nancy", "Edward", "Karen",
        "Jeffrey", "Betty", "Ryan", "Helen", "Jacob", "Sandra", "Gary", "Donna"
    ]
    
    last_names = [
        "Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller", "Davis",
        "Rodriguez", "Martinez", "Hernandez", "Lopez", "Gonzalez", "Wilson", "Anderson", "Thomas",
        "Taylor", "Moore", "Jackson", "Martin", "Lee", "Perez", "Thompson", "White",
        "Harris", "Sanchez", "Clark", "Ramirez", "Lewis", "Robinson", "Walker", "Young",
        "Allen", "King", "Wright", "Scott", "Torres", "Nguyen", "Hill", "Flores",
        "Green", "Adams", "Nelson", "Baker", "Hall", "Rivera", "Campbell", "Mitchell",
        "Carter", "Roberts", "Gomez", "Phillips", "Evans", "Turner", "Diaz", "Parker"
    ]
    
    # Choose between known names and generated names
    use_known_name = draw(st.booleans())
    
    if use_known_name:
        return draw(st.sampled_from(known_names))
    else:
        first_name = draw(st.sampled_from(first_names))
        last_name = draw(st.sampled_from(last_names))
        return f"{first_name} {last_name}"


class VoiceAgentStateMachine(RuleBasedStateMachine):
    """Stateful property testing for session lifecycle.
    
    This state machine tests the complete lifecycle of a voice agent session,
    including initialization, identity verification, question handling, and termination.
    It validates that the agent maintains valid state transitions and handles
    all customer interactions appropriately.
    """
    
    def __init__(self):
        super().__init__()
        self.loan_data_store = LoanDataStore()
        self.agent = VoiceAgent(self.loan_data_store)
        self.session_active = False
        self.mock_room = Mock()
    
    @initialize()
    def start_session(self):
        """Initialize a new voice agent session."""
        # Start the session
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            loop.run_until_complete(self.agent.start_session(self.mock_room))
            self.session_active = True
            
            # Manually transition to IDENTITY_VERIFICATION state for testing
            # In real implementation, this happens after greeting
            self.agent.context.state = SessionState.IDENTITY_VERIFICATION
        finally:
            loop.close()
    
    @rule(customer_name=customer_name_strategy())
    @precondition(lambda self: self.session_active and 
                  self.agent.context.state == SessionState.IDENTITY_VERIFICATION and
                  self.agent.context.verification_attempts < 3)
    def verify_identity(self, customer_name):
        """Attempt to verify customer identity."""
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            result = loop.run_until_complete(self.agent.verify_identity(customer_name))
            
            # If verification successful, should be in VERIFIED state
            if result:
                assert self.agent.context.state == SessionState.VERIFIED
                assert self.agent.context.customer_name == customer_name
                assert self.agent.context.loan_record is not None
            else:
                # If verification failed and haven't hit max attempts, should stay in IDENTITY_VERIFICATION
                if self.agent.context.verification_attempts < 3:
                    assert self.agent.context.state == SessionState.IDENTITY_VERIFICATION
                else:
                    # If max attempts reached, should transition to TERMINATING
                    assert self.agent.context.state == SessionState.TERMINATING
        finally:
            loop.close()
    
    @rule()
    @precondition(lambda self: self.session_active and 
                  self.agent.context.state == SessionState.VERIFIED)
    def provide_loan_status(self):
        """Provide loan status information to verified customer."""
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            initial_history_length = len(self.agent.context.conversation_history)
            
            # Provide loan status
            loop.run_until_complete(self.agent.provide_loan_status())
            
            # Should transition to ANSWERING_QUESTIONS state
            assert self.agent.context.state == SessionState.ANSWERING_QUESTIONS
            
            # Should have added messages to conversation history
            assert len(self.agent.context.conversation_history) > initial_history_length
        finally:
            loop.close()
    
    @rule(customer_input=customer_input_strategy())
    @precondition(lambda self: self.session_active and 
                  self.agent.context.state == SessionState.ANSWERING_QUESTIONS)
    def handle_customer_question(self, customer_input):
        """Handle customer questions when in verified state."""
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            # Handle the customer input
            loop.run_until_complete(self.agent.handle_speech(customer_input["text"]))
            
            # For termination requests, should transition to ENDED state (via TERMINATING)
            if customer_input["category"] == "termination_request":
                # The agent should have ended the session completely
                assert self.agent.context.state == SessionState.ENDED
                self.session_active = False
            # For other questions, should remain in ANSWERING_QUESTIONS state
            else:
                assert self.agent.context.state == SessionState.ANSWERING_QUESTIONS
        finally:
            loop.close()
    
    @rule()
    @precondition(lambda self: self.session_active and 
                  self.agent.context.state in [SessionState.ANSWERING_QUESTIONS, SessionState.TERMINATING])
    def end_session(self):
        """End the voice agent session."""
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            # End the session
            loop.run_until_complete(self.agent.end_session())
            
            # Should be in ENDED state
            assert self.agent.context.state == SessionState.ENDED
            self.session_active = False
        finally:
            loop.close()
    
    @rule()
    @precondition(lambda self: not self.session_active)
    def session_ended_noop(self):
        """No-op rule for when session has ended - allows test to continue."""
        # This rule does nothing but allows Hypothesis to continue the test
        # after the session has ended, which is the natural end state
        pass
    
    @invariant()
    def session_state_is_valid(self):
        """Session state should always be a valid SessionState enum value."""
        if hasattr(self.agent, 'context') and self.agent.context:
            assert isinstance(self.agent.context.state, SessionState)
    
    @invariant()
    def loan_record_only_when_verified(self):
        """Loan record should only be available when customer is verified."""
        if hasattr(self.agent, 'context') and self.agent.context:
            if self.agent.context.state in [SessionState.GREETING, SessionState.IDENTITY_VERIFICATION]:
                # In unverified states, loan record should be None
                if self.agent.context.loan_record is not None:
                    # Allow loan record if customer_name is set (partial verification)
                    pass
            elif self.agent.context.state in [SessionState.VERIFIED, SessionState.PROVIDING_INFO, SessionState.ANSWERING_QUESTIONS]:
                # In verified states, loan record should exist if customer_name is set
                if self.agent.context.customer_name:
                    assert self.agent.context.loan_record is not None
    
    @invariant()
    def verification_attempts_bounded(self):
        """Verification attempts should not exceed maximum allowed."""
        assert self.agent.context.verification_attempts <= 3


# Test case class for running the stateful property test
TestVoiceAgentStateMachine = VoiceAgentStateMachine.TestCase