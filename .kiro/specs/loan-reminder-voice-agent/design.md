# Design Document: Loan Reminder Voice Agent

## Overview

The Loan Reminder Voice Agent is a conversational AI system built on the LiveKit Agents framework that enables customers to check their loan status through natural voice interactions. The system processes English speech input, retrieves loan information from dummy data, and responds with synthesized voice output.

The agent follows a standard voice pipeline architecture: Speech-to-Text (STT) → Large Language Model (LLM) → Text-to-Speech (TTS). This design leverages LiveKit's built-in services for real-time voice communication and integrates with modern AI services for speech processing and natural language understanding.

Key design goals:
- Natural, conversational interaction with interruption support
- Reliable identity verification before information disclosure
- Graceful error handling and recovery
- Stateful session management
- Modular architecture for future database integration

## Architecture

### System Components

```mermaid
graph TB
    Customer[Customer Voice Input]
    LiveKit[LiveKit Room]
    Agent[Voice Agent Core]
    STT[STT Service]
    LLM[LLM Service]
    TTS[TTS Service]
    Data[Loan Data Store]
    
    Customer -->|Audio Stream| LiveKit
    LiveKit -->|Audio| Agent
    Agent -->|Audio| STT
    STT -->|Text| Agent
    Agent -->|Prompt| LLM
    LLM -->|Response| Agent
    Agent -->|Text| TTS
    TTS -->|Audio| Agent
    Agent -->|Audio Stream| LiveKit
    LiveKit -->|Audio| Customer
    Agent -->|Query| Data
    Data -->|Loan Record| Agent
```

### Component Responsibilities

**Voice Agent Core**
- Manages session lifecycle (connection, conversation, termination)
- Orchestrates the STT → LLM → TTS pipeline
- Maintains conversation state and context
- Handles customer identity verification
- Implements interruption detection and handling
- Coordinates error recovery strategies

**STT Service (Speech-to-Text)**
- Converts customer voice input to text transcriptions
- Provides real-time streaming transcription
- Detects speech boundaries and pauses
- Supports English language processing

**LLM Service (Large Language Model)**
- Processes customer intent from transcribed text
- Generates contextually appropriate responses
- Maintains conversation history and context
- Handles clarification requests and edge cases

**TTS Service (Text-to-Speech)**
- Converts agent responses to natural-sounding speech
- Supports interruption and cancellation
- Provides English voice synthesis
- Maintains consistent voice characteristics

**Loan Data Store**
- Provides in-memory storage of dummy loan records
- Supports lookup by customer name
- Returns structured loan information
- Initializes with predefined test data

**LiveKit Room**
- Manages real-time audio streaming
- Handles network connectivity
- Provides session infrastructure
- Supports multiple concurrent sessions

## Components and Interfaces

### Voice Agent Core

```python
class VoiceAgent:
    """Main agent orchestrating voice interactions."""
    
    def __init__(self, loan_data_store: LoanDataStore):
        """Initialize agent with loan data and services."""
        
    async def start_session(self, room: rtc.Room) -> None:
        """Begin a new customer session."""
        
    async def handle_speech(self, text: str) -> None:
        """Process transcribed customer speech."""
        
    async def verify_identity(self, customer_name: str) -> bool:
        """Verify customer identity against loan records."""
        
    async def provide_loan_status(self) -> None:
        """Deliver loan information to verified customer."""
        
    async def handle_question(self, question: str) -> None:
        """Process and respond to customer questions."""
        
    async def end_session(self) -> None:
        """Gracefully terminate the session."""
```

### Session State Manager

```python
class SessionState(Enum):
    """Possible states during a voice session."""
    INITIALIZING = "initializing"
    GREETING = "greeting"
    IDENTITY_VERIFICATION = "identity_verification"
    VERIFIED = "verified"
    PROVIDING_INFO = "providing_info"
    ANSWERING_QUESTIONS = "answering_questions"
    TERMINATING = "terminating"
    ENDED = "ended"

class ConversationContext:
    """Maintains state and context for a session."""
    
    state: SessionState
    customer_name: Optional[str]
    loan_record: Optional[LoanRecord]
    conversation_history: List[Dict[str, str]]
    last_activity: datetime
    verification_attempts: int
```

### Loan Data Store

```python
@dataclass
class LoanRecord:
    """Structure for loan information."""
    customer_name: str
    original_amount: Decimal
    current_balance: Decimal
    next_due_date: date
    payment_status: PaymentStatus

class PaymentStatus(Enum):
    """Loan payment status values."""
    CURRENT = "current"
    OVERDUE = "overdue"
    PAID_OFF = "paid_off"

class LoanDataStore:
    """In-memory storage for dummy loan data."""
    
    def __init__(self):
        """Initialize with dummy loan records."""
        
    def find_by_name(self, name: str) -> Optional[LoanRecord]:
        """Retrieve loan record by customer name (case-insensitive)."""
        
    def get_all_records(self) -> List[LoanRecord]:
        """Return all loan records for testing."""
```

### Pipeline Integration

```python
class VoicePipeline:
    """Manages the STT → LLM → TTS pipeline."""
    
    def __init__(self, 
                 stt_service: agents.stt.STT,
                 llm_service: agents.llm.LLM,
                 tts_service: agents.tts.TTS):
        """Initialize pipeline with LiveKit services."""
        
    async def process_audio(self, audio_stream) -> str:
        """Convert audio to text via STT."""
        
    async def generate_response(self, 
                               user_input: str, 
                               context: ConversationContext) -> str:
        """Generate response via LLM with conversation context."""
        
    async def synthesize_speech(self, text: str) -> AudioStream:
        """Convert text to speech via TTS."""
        
    def cancel_current_speech(self) -> None:
        """Stop ongoing TTS output for interruption handling."""
```

### Interruption Handler

```python
class InterruptionHandler:
    """Detects and manages customer interruptions."""
    
    def __init__(self, pipeline: VoicePipeline):
        """Initialize with reference to voice pipeline."""
        
    def on_speech_detected(self) -> None:
        """Called when customer starts speaking."""
        
    def is_agent_speaking(self) -> bool:
        """Check if agent is currently outputting speech."""
        
    async def handle_interruption(self) -> None:
        """Cancel agent speech and prepare for customer input."""
```

## Data Models

### Dummy Loan Data

The system initializes with at least 5 predefined loan records for testing:

```python
DUMMY_LOAN_DATA = [
    LoanRecord(
        customer_name="John Smith",
        original_amount=Decimal("25000.00"),
        current_balance=Decimal("18500.00"),
        next_due_date=date(2024, 2, 15),
        payment_status=PaymentStatus.CURRENT
    ),
    LoanRecord(
        customer_name="Sarah Johnson",
        original_amount=Decimal("50000.00"),
        current_balance=Decimal("42300.00"),
        next_due_date=date(2024, 1, 28),
        payment_status=PaymentStatus.OVERDUE
    ),
    LoanRecord(
        customer_name="Michael Chen",
        original_amount=Decimal("15000.00"),
        current_balance=Decimal("0.00"),
        next_due_date=date(2023, 12, 1),
        payment_status=PaymentStatus.PAID_OFF
    ),
    LoanRecord(
        customer_name="Emily Rodriguez",
        original_amount=Decimal("35000.00"),
        current_balance=Decimal("28750.00"),
        next_due_date=date(2024, 2, 10),
        payment_status=PaymentStatus.CURRENT
    ),
    LoanRecord(
        customer_name="David Williams",
        original_amount=Decimal("60000.00"),
        current_balance=Decimal("55200.00"),
        next_due_date=date(2024, 2, 5),
        payment_status=PaymentStatus.CURRENT
    )
]
```

### Conversation Flow State Machine

```
[INITIALIZING] → [GREETING] → [IDENTITY_VERIFICATION]
                                      ↓
                                 [VERIFIED]
                                      ↓
                              [PROVIDING_INFO]
                                      ↓
                           [ANSWERING_QUESTIONS] ⟲
                                      ↓
                              [TERMINATING] → [ENDED]
```

State transitions:
- INITIALIZING → GREETING: Services initialized, session established
- GREETING → IDENTITY_VERIFICATION: Welcome message delivered
- IDENTITY_VERIFICATION → VERIFIED: Customer name matched to loan record
- IDENTITY_VERIFICATION → IDENTITY_VERIFICATION: Retry on failed match
- VERIFIED → PROVIDING_INFO: Identity confirmed
- PROVIDING_INFO → ANSWERING_QUESTIONS: Initial loan status delivered
- ANSWERING_QUESTIONS → ANSWERING_QUESTIONS: Additional questions handled
- ANSWERING_QUESTIONS → TERMINATING: Customer or agent initiates end
- TERMINATING → ENDED: Goodbye message delivered, resources released

### LLM Context Structure

The LLM receives structured context for each interaction:

```python
{
    "system_prompt": "You are a helpful loan reminder agent...",
    "conversation_history": [
        {"role": "assistant", "content": "Hello, I'm your loan reminder agent..."},
        {"role": "user", "content": "Hi, my name is John Smith"},
        {"role": "assistant", "content": "Thank you, John. Let me verify..."}
    ],
    "customer_data": {
        "name": "John Smith",
        "loan": {
            "original_amount": 25000.00,
            "current_balance": 18500.00,
            "next_due_date": "February 15, 2024",
            "payment_status": "current"
        }
    },
    "current_state": "answering_questions",
    "available_actions": ["provide_balance", "provide_due_date", "end_session"]
}
```


## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system—essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

### Property Reflection

After analyzing all acceptance criteria, I identified several areas of redundancy:

- Properties 2.5 and 7.2 both test interruption handling - combined into single property
- Properties 5.2, 5.3, 5.4 test individual fields in loan status response - combined into comprehensive property
- Properties 6.1, 6.2, 6.3, 6.4 test individual question responses - combined into property about question-answer mapping
- Properties 4.1 and 10.2 both test data loading at initialization - kept as single example
- Properties 10.1 and 10.3 test initialization sequence - combined into single example

### Property 1: Session Greeting Generation

*For any* session initialization, the agent should produce a greeting message that is delivered to the customer.

**Validates: Requirements 1.2**

### Property 2: Session Persistence Until Termination

*For any* active session, the session should remain in an active state until an explicit termination event (customer request, agent request, or network disconnection) occurs.

**Validates: Requirements 1.4**

### Property 3: STT Text Output

*For any* audio input during an active session, the STT service should produce a non-empty text transcription.

**Validates: Requirements 2.1**

### Property 4: LLM Response Generation

*For any* text input from STT, the LLM service should generate a non-empty response text.

**Validates: Requirements 2.2**

### Property 5: TTS Audio Output

*For any* text response from LLM, the TTS service should produce audio output.

**Validates: Requirements 2.3**

### Property 6: Complete Pipeline Execution

*For any* customer utterance, the system should invoke all three services (STT, LLM, TTS) in sequence.

**Validates: Requirements 2.4**

### Property 7: Interruption Handling

*For any* ongoing TTS output, when customer speech is detected, the system should cancel the current TTS output and process the new customer input.

**Validates: Requirements 2.5, 7.2**

### Property 8: Identity Lookup Execution

*For any* customer name provided during identity verification, the system should perform a lookup against the loan data store.

**Validates: Requirements 3.2**

### Property 9: Successful Identity Verification

*For any* customer name that exists in the loan data store, the agent should confirm the identity and transition to the VERIFIED state.

**Validates: Requirements 3.3**

### Property 10: Failed Identity Verification

*For any* customer name that does not exist in the loan data store, the agent should inform the customer of the failure and offer retry or termination options.

**Validates: Requirements 3.4**

### Property 11: Information Disclosure Protection

*For any* session state, loan-specific information should only be provided when the session state is VERIFIED or later in the state machine.

**Validates: Requirements 3.5**

### Property 12: Loan Record Structure Completeness

*For any* loan record in the data store, it should contain all required fields: customer_name, original_amount, current_balance, next_due_date, and payment_status.

**Validates: Requirements 4.2**

### Property 13: Balance Invariant

*For any* loan record, the current_balance should be less than or equal to the original_amount.

**Validates: Requirements 4.4**

### Property 14: Payment Status Validity

*For any* loan record, the payment_status should be one of the valid enum values: CURRENT, OVERDUE, or PAID_OFF.

**Validates: Requirements 4.5**

### Property 15: Loan Record Retrieval

*For any* verified customer identity, the system should retrieve the associated loan record from the data store.

**Validates: Requirements 5.1**

### Property 16: Complete Loan Status Information

*For any* loan status response, the response should include all three required pieces of information: current balance, next due date, and payment status from the loan record.

**Validates: Requirements 5.2, 5.3, 5.4**

### Property 17: Question-Answer Mapping

*For any* customer question about a specific loan field (balance, due date, status, or original amount), the agent's response should contain the correct value from the customer's loan record.

**Validates: Requirements 6.1, 6.2, 6.3, 6.4**

### Property 18: Out-of-Scope Question Handling

*For any* customer question that is not about loan information, the agent should provide a fallback response acknowledging the limitation and offering to continue or end the session.

**Validates: Requirements 6.5**

### Property 19: Clarification Request for Ambiguous Input

*For any* customer input that is ambiguous or unclear, the agent should generate a clarification request before proceeding with the conversation.

**Validates: Requirements 7.3**

### Property 20: Empathetic Response to Negative Emotion

*For any* customer input expressing frustration or confusion, the agent should generate a response that acknowledges the emotion and offers assistance.

**Validates: Requirements 7.5**

### Property 21: Termination Request Handling

*For any* customer termination request (goodbye, end call, etc.), the agent should confirm the termination and transition to the TERMINATING state.

**Validates: Requirements 8.1**

### Property 22: Continuation Offer After Information Delivery

*For any* session where loan information has been provided, the agent should ask if the customer needs anything else before ending the session.

**Validates: Requirements 8.2**

### Property 23: Resource Cleanup on Termination

*For any* session termination, all resources associated with that session (audio streams, service connections, context data) should be released.

**Validates: Requirements 8.3**

### Property 24: STT Error Recovery

*For any* STT service failure, the agent should generate a retry request asking the customer to repeat their statement.

**Validates: Requirements 9.1**

### Property 25: TTS Error Retry Logic

*For any* TTS service failure, the system should attempt to regenerate the speech output exactly once before reporting an error to the customer.

**Validates: Requirements 9.2**

### Property 26: LLM Error Fallback

*For any* LLM service failure, the agent should provide a fallback message and offer to retry or end the session.

**Validates: Requirements 9.3**

### Property 27: Network Disconnection Cleanup

*For any* network disconnection event, the system should log the current session state and clean up all associated resources.

**Validates: Requirements 9.4**

### Property 28: Error Logging Completeness

*For any* error that occurs during a session, a log entry should be created containing a timestamp, session identifier, and error details.

**Validates: Requirements 9.5**

### Property 29: Initialization Failure Handling

*For any* service initialization failure, the system should log the failure and prevent new session connections until the issue is resolved.

**Validates: Requirements 10.4**

## Error Handling

### Error Categories and Strategies

**Service Failures (STT, LLM, TTS)**
- Strategy: Retry once, then fallback to user-friendly error message
- User Impact: Minimal - customer is informed and offered alternatives
- Recovery: Automatic retry for transient failures
- Logging: Full error details with service name, timestamp, session ID

**Network Disconnections**
- Strategy: Detect disconnection, log session state, clean up resources
- User Impact: Session ends abruptly but gracefully
- Recovery: Customer can reconnect and start new session
- Logging: Session state snapshot, disconnection timestamp, cleanup status

**Identity Verification Failures**
- Strategy: Allow up to 3 retry attempts, then offer to end session
- User Impact: Customer can retry with different name variations
- Recovery: Manual retry by customer
- Logging: Failed name attempts (without PII in production), attempt count

**Data Inconsistencies**
- Strategy: Validate loan records at initialization, reject invalid data
- User Impact: None if caught at startup
- Recovery: Fix data and restart agent
- Logging: Validation errors with record details

**Timeout Scenarios**
- Strategy: Prompt customer after 30s inactivity, auto-terminate after 40s total
- User Impact: Prevents abandoned sessions from consuming resources
- Recovery: Customer can reconnect
- Logging: Timeout event with last activity timestamp

### Error Response Templates

```python
ERROR_RESPONSES = {
    "stt_failure": "I'm sorry, I didn't catch that. Could you please repeat?",
    "llm_failure": "I'm having trouble processing your request. Would you like to try again or end the call?",
    "tts_failure": "I'm experiencing technical difficulties with my voice output. Let me try again.",
    "identity_not_found": "I couldn't find a loan record under that name. Could you please verify your name or try again?",
    "network_error": "I'm sorry, we've lost connection. Please call back when you're ready.",
    "unknown_error": "I apologize, but I'm experiencing technical difficulties. Would you like to end the call?"
}
```

### Graceful Degradation

When services fail, the agent follows this degradation path:

1. **Primary**: Full voice pipeline (STT → LLM → TTS)
2. **Degraded**: Retry failed service once
3. **Fallback**: Pre-defined error response via TTS
4. **Last Resort**: Log error and terminate session gracefully

## Testing Strategy

### Dual Testing Approach

The testing strategy employs both unit tests and property-based tests to ensure comprehensive coverage:

**Unit Tests** focus on:
- Specific examples of conversation flows (greeting, identity verification, loan status delivery)
- Edge cases (empty input, malformed data, boundary conditions)
- Error conditions (service failures, network disconnections)
- Integration points between components
- State machine transitions

**Property-Based Tests** focus on:
- Universal properties that hold across all inputs
- Invariants (balance ≤ original amount, valid payment status)
- Round-trip properties (state transitions)
- Comprehensive input coverage through randomization

Both approaches are complementary and necessary. Unit tests catch specific bugs and validate concrete scenarios, while property tests verify general correctness across a wide input space.

### Property-Based Testing Configuration

**Framework**: Hypothesis (Python)

**Configuration**:
- Minimum 100 iterations per property test
- Custom strategies for generating loan records, customer names, conversation inputs
- Stateful testing for session lifecycle validation

**Test Tagging**:
Each property test must include a comment referencing its design document property:

```python
@given(loan_record=loan_record_strategy())
def test_balance_invariant(loan_record):
    """
    Feature: loan-reminder-voice-agent, Property 13: Balance Invariant
    For any loan record, the current_balance should be less than or equal to the original_amount.
    """
    assert loan_record.current_balance <= loan_record.original_amount
```

### Test Data Strategies

**Loan Record Generation**:
```python
from hypothesis import strategies as st

@st.composite
def loan_record_strategy(draw):
    """Generate valid loan records for property testing."""
    original_amount = draw(st.decimals(min_value=1000, max_value=100000, places=2))
    current_balance = draw(st.decimals(min_value=0, max_value=original_amount, places=2))
    payment_status = draw(st.sampled_from(PaymentStatus))
    
    return LoanRecord(
        customer_name=draw(st.text(min_size=1, max_size=50)),
        original_amount=original_amount,
        current_balance=current_balance,
        next_due_date=draw(st.dates()),
        payment_status=payment_status
    )
```

**Conversation Input Generation**:
```python
@st.composite
def customer_input_strategy(draw):
    """Generate various customer inputs for testing."""
    input_types = [
        "greeting",
        "name_provision",
        "balance_question",
        "due_date_question",
        "status_question",
        "original_amount_question",
        "out_of_scope_question",
        "termination_request",
        "unclear_input",
        "frustrated_input"
    ]
    return draw(st.sampled_from(input_types))
```

### Integration Testing

**LiveKit Integration**:
- Test with LiveKit's local development server
- Mock audio streams for STT input
- Verify TTS output generation
- Test room connection and disconnection

**Service Integration**:
- Mock STT, LLM, TTS services for unit tests
- Use real services in integration tests
- Test service failure scenarios with fault injection

### Test Coverage Goals

- Line coverage: >90%
- Branch coverage: >85%
- Property test iterations: 100+ per property
- All 29 correctness properties implemented as tests
- All error paths tested with fault injection

### Example Test Structure

```python
# Unit Test Example
def test_greeting_on_session_start():
    """Test that agent greets customer when session starts."""
    agent = VoiceAgent(loan_data_store)
    session = agent.start_session(mock_room)
    
    assert session.state == SessionState.GREETING
    assert "hello" in session.last_message.lower()

# Property Test Example
@given(customer_name=st.text(min_size=1))
def test_identity_lookup_execution(customer_name):
    """
    Feature: loan-reminder-voice-agent, Property 8: Identity Lookup Execution
    For any customer name provided during identity verification, 
    the system should perform a lookup against the loan data store.
    """
    agent = VoiceAgent(loan_data_store)
    with patch.object(loan_data_store, 'find_by_name') as mock_lookup:
        agent.verify_identity(customer_name)
        mock_lookup.assert_called_once_with(customer_name)

# Stateful Property Test Example
class VoiceAgentStateMachine(RuleBasedStateMachine):
    """Stateful property testing for session lifecycle."""
    
    def __init__(self):
        super().__init__()
        self.agent = VoiceAgent(loan_data_store)
        self.session = None
    
    @rule()
    def start_session(self):
        """Start a new session."""
        assume(self.session is None)
        self.session = self.agent.start_session(mock_room)
    
    @rule(name=st.text(min_size=1))
    def verify_identity(self, name):
        """Attempt identity verification."""
        assume(self.session is not None)
        assume(self.session.state == SessionState.IDENTITY_VERIFICATION)
        self.agent.verify_identity(name)
    
    @rule()
    def end_session(self):
        """End the session."""
        assume(self.session is not None)
        self.agent.end_session()
        self.session = None
    
    @invariant()
    def session_state_valid(self):
        """Session state should always be valid."""
        if self.session:
            assert self.session.state in SessionState

TestVoiceAgent = VoiceAgentStateMachine.TestCase
```

