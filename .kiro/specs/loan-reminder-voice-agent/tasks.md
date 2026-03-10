# Implementation Plan: Loan Reminder Voice Agent

## Overview

This implementation plan breaks down the loan reminder voice agent into discrete coding tasks. The agent uses the LiveKit Agents framework with Python to create a conversational AI system that processes voice input, verifies customer identity, and provides loan status information through natural speech.

The implementation follows a bottom-up approach: starting with data models and core infrastructure, then building the voice pipeline, adding session management and conversation logic, and finally integrating error handling and testing throughout.

## Tasks

- [x] 1. Set up project structure and dependencies
  - Create Python project with virtual environment
  - Install LiveKit Agents SDK (`livekit-agents`)
  - Install required dependencies: `livekit`, `python-dotenv`, `hypothesis` (for property testing)
  - Create project directory structure: `src/`, `tests/`, `data/`
  - Set up `.env` file template for API keys (STT, LLM, TTS service credentials)
  - _Requirements: 10.1, 10.2_

- [x] 2. Implement loan data models and store
  - [x] 2.1 Create data models for loan records
    - Define `PaymentStatus` enum with values: CURRENT, OVERDUE, PAID_OFF
    - Define `LoanRecord` dataclass with fields: customer_name, original_amount, current_balance, next_due_date, payment_status
    - Use `Decimal` for monetary amounts and `date` for dates
    - _Requirements: 4.2_
  
  - [x] 2.2 Write property test for loan record structure
    - **Property 12: Loan Record Structure Completeness**
    - **Validates: Requirements 4.2**
  
  - [x] 2.3 Write property test for balance invariant
    - **Property 13: Balance Invariant**
    - **Validates: Requirements 4.4**
  
  - [x] 2.4 Write property test for payment status validity
    - **Property 14: Payment Status Validity**
    - **Validates: Requirements 4.5**
  
  - [x] 2.5 Implement LoanDataStore class
    - Create in-memory storage with dictionary keyed by lowercase customer name
    - Implement `find_by_name(name: str)` method with case-insensitive lookup
    - Implement `get_all_records()` method for testing
    - Initialize with 5 dummy loan records as specified in design
    - _Requirements: 4.1, 4.3_
  
  - [x] 2.6 Write unit tests for LoanDataStore
    - Test case-insensitive name lookup
    - Test retrieval of all 5 dummy records
    - Test lookup with non-existent name returns None
    - _Requirements: 4.1, 4.3_

- [x] 3. Implement session state management
  - [x] 3.1 Create session state models
    - Define `SessionState` enum with states: INITIALIZING, GREETING, IDENTITY_VERIFICATION, VERIFIED, PROVIDING_INFO, ANSWERING_QUESTIONS, TERMINATING, ENDED
    - Define `ConversationContext` class with fields: state, customer_name, loan_record, conversation_history, last_activity, verification_attempts
    - _Requirements: 1.2, 3.1_
  
  - [x] 3.2 Write property test for session persistence
    - **Property 2: Session Persistence Until Termination**
    - **Validates: Requirements 1.4**
  
  - [x] 3.3 Implement state transition logic
    - Create method to validate and execute state transitions
    - Implement state machine transitions as specified in design
    - Add validation to prevent invalid state transitions
    - _Requirements: 1.2, 1.4, 3.5_

- [x] 4. Checkpoint - Ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.

- [x] 5. Implement voice pipeline integration
  - [x] 5.1 Create VoicePipeline class
    - Initialize with LiveKit STT, LLM, and TTS service instances
    - Implement `process_audio(audio_stream)` method to convert audio to text via STT
    - Implement `generate_response(user_input, context)` method to generate LLM responses with conversation context
    - Implement `synthesize_speech(text)` method to convert text to audio via TTS
    - Implement `cancel_current_speech()` method for interruption handling
    - _Requirements: 2.1, 2.2, 2.3, 2.4_
  
  - [x] 5.2 Write property test for STT text output
    - **Property 3: STT Text Output**
    - **Validates: Requirements 2.1**
  
  - [x] 5.3 Write property test for LLM response generation
    - **Property 4: LLM Response Generation**
    - **Validates: Requirements 2.2**
  
  - [x] 5.4 Write property test for TTS audio output
    - **Property 5: TTS Audio Output**
    - **Validates: Requirements 2.3**
  
  - [x] 5.5 Write property test for complete pipeline execution
    - **Property 6: Complete Pipeline Execution**
    - **Validates: Requirements 2.4**
  
  - [x] 5.6 Implement InterruptionHandler class
    - Initialize with reference to VoicePipeline
    - Implement `on_speech_detected()` callback
    - Implement `is_agent_speaking()` status check
    - Implement `handle_interruption()` to cancel TTS and prepare for new input
    - _Requirements: 2.5, 7.2_
  
  - [x] 5.7 Write property test for interruption handling
    - **Property 7: Interruption Handling**
    - **Validates: Requirements 2.5, 7.2**

- [x] 6. Implement core VoiceAgent class
  - [x] 6.1 Create VoiceAgent initialization
    - Accept LoanDataStore instance in constructor
    - Initialize VoicePipeline with STT, LLM, TTS services from LiveKit
    - Initialize InterruptionHandler
    - Set up error response templates as defined in design
    - _Requirements: 10.1_
  
  - [x] 6.2 Implement session lifecycle methods
    - Implement `start_session(room)` to establish connection and initialize ConversationContext
    - Implement `end_session()` to clean up resources and close connection
    - Add session timeout tracking (30s inactivity warning, 40s auto-terminate)
    - _Requirements: 1.1, 1.3, 8.3, 8.4_
  
  - [x] 6.3 Write property test for session greeting generation
    - **Property 1: Session Greeting Generation**
    - **Validates: Requirements 1.2**
  
  - [x] 6.4 Write property test for resource cleanup on termination
    - **Property 23: Resource Cleanup on Termination**
    - **Validates: Requirements 8.3**
  
  - [x] 6.5 Write unit tests for session lifecycle
    - Test session establishment within 3 seconds
    - Test graceful termination within 2 seconds
    - Test timeout handling (30s warning, 40s auto-terminate)
    - _Requirements: 1.1, 1.3, 8.4_

- [x] 7. Checkpoint - Ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.

- [x] 8. Implement identity verification logic
  - [x] 8.1 Implement identity verification methods
    - Implement `verify_identity(customer_name)` to lookup customer in LoanDataStore
    - Track verification attempts in ConversationContext (max 3 attempts)
    - Update session state to VERIFIED on successful match
    - Provide retry or termination options on failed match
    - _Requirements: 3.2, 3.3, 3.4_
  
  - [x] 8.2 Write property test for identity lookup execution
    - **Property 8: Identity Lookup Execution**
    - **Validates: Requirements 3.2**
  
  - [x] 8.3 Write property test for successful identity verification
    - **Property 9: Successful Identity Verification**
    - **Validates: Requirements 3.3**
  
  - [x] 8.4 Write property test for failed identity verification
    - **Property 10: Failed Identity Verification**
    - **Validates: Requirements 3.4**
  
  - [x] 8.5 Write property test for information disclosure protection
    - **Property 11: Information Disclosure Protection**
    - **Validates: Requirements 3.5**
  
  - [x] 8.6 Write unit tests for identity verification edge cases
    - Test case variations (uppercase, lowercase, mixed case)
    - Test name with extra whitespace
    - Test maximum retry attempts (3)
    - _Requirements: 3.2, 3.3, 3.4_

- [x] 9. Implement loan information delivery
  - [x] 9.1 Implement loan status delivery methods
    - Implement `provide_loan_status()` to retrieve and format loan information
    - Format currency values with proper decimal places
    - Format dates in natural language (e.g., "February 15, 2024")
    - Include all three required fields: balance, due date, payment status
    - Ensure delivery within 5 seconds of request
    - _Requirements: 5.1, 5.2, 5.3, 5.4, 5.5_
  
  - [x] 9.2 Write property test for loan record retrieval
    - **Property 15: Loan Record Retrieval**
    - **Validates: Requirements 5.1**
  
  - [x] 9.3 Write property test for complete loan status information
    - **Property 16: Complete Loan Status Information**
    - **Validates: Requirements 5.2, 5.3, 5.4**
  
  - [x] 9.4 Write unit tests for loan information formatting
    - Test currency formatting (Decimal to string with 2 decimal places)
    - Test date formatting (date to natural language)
    - Test payment status display (enum to user-friendly text)
    - Test response time (< 5 seconds)
    - _Requirements: 5.2, 5.3, 5.4, 5.5_

- [x] 10. Implement conversational question handling
  - [x] 10.1 Implement question processing methods
    - Implement `handle_question(question)` to route questions to appropriate handlers
    - Create handlers for balance, due date, status, and original amount questions
    - Implement fallback handler for out-of-scope questions
    - Update conversation_history in ConversationContext after each exchange
    - _Requirements: 6.1, 6.2, 6.3, 6.4, 6.5_
  
  - [x] 10.2 Write property test for question-answer mapping
    - **Property 17: Question-Answer Mapping**
    - **Validates: Requirements 6.1, 6.2, 6.3, 6.4**
  
  - [x] 10.3 Write property test for out-of-scope question handling
    - **Property 18: Out-of-Scope Question Handling**
    - **Validates: Requirements 6.5**
  
  - [x] 10.4 Write unit tests for specific question types
    - Test balance question with various phrasings
    - Test due date question with various phrasings
    - Test status question with various phrasings
    - Test original amount question with various phrasings
    - Test out-of-scope questions (weather, news, etc.)
    - _Requirements: 6.1, 6.2, 6.3, 6.4, 6.5_

- [x] 11. Checkpoint - Ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.

- [x] 12. Implement natural conversation flow features
  - [x] 12.1 Implement conversation flow enhancements
    - Add 1-second pause detection before agent responds
    - Implement clarification request generation for ambiguous input
    - Add empathetic response templates for frustrated/confused customers
    - Use conversational language in all agent responses
    - _Requirements: 7.1, 7.3, 7.4, 7.5_
  
  - [x] 12.2 Write property test for clarification requests
    - **Property 19: Clarification Request for Ambiguous Input**
    - **Validates: Requirements 7.3**
  
  - [x] 12.3 Write property test for empathetic responses
    - **Property 20: Empathetic Response to Negative Emotion**
    - **Validates: Requirements 7.5**
  
  - [x] 12.4 Write unit tests for conversation flow
    - Test pause detection (1 second minimum)
    - Test conversational vs robotic language
    - Test clarification for unclear input
    - Test empathetic responses to frustration
    - _Requirements: 7.1, 7.3, 7.4, 7.5_

- [x] 13. Implement session termination handling
  - [x] 13.1 Implement termination methods
    - Detect termination keywords (goodbye, end call, etc.)
    - Implement continuation offer after information delivery
    - Add confirmation message before disconnection
    - Ensure resource cleanup on all termination paths
    - _Requirements: 8.1, 8.2, 8.3_
  
  - [x] 13.2 Write property test for termination request handling
    - **Property 21: Termination Request Handling**
    - **Validates: Requirements 8.1**
  
  - [x] 13.3 Write property test for continuation offer
    - **Property 22: Continuation Offer After Information Delivery**
    - **Validates: Requirements 8.2**
  
  - [x] 13.4 Write unit tests for termination scenarios
    - Test customer-initiated termination
    - Test agent-initiated termination after information delivery
    - Test termination confirmation message
    - Test resource cleanup verification
    - _Requirements: 8.1, 8.2, 8.3_

- [x] 14. Implement error handling and recovery
  - [x] 14.1 Implement STT error handling
    - Catch STT service exceptions
    - Generate retry request for customer to repeat
    - Log error with timestamp and session ID
    - _Requirements: 9.1, 9.5_
  
  - [x] 14.2 Write property test for STT error recovery
    - **Property 24: STT Error Recovery**
    - **Validates: Requirements 9.1**
  
  - [x] 14.3 Implement TTS error handling
    - Catch TTS service exceptions
    - Implement single retry attempt
    - Provide error message if retry fails
    - Log error with timestamp and session ID
    - _Requirements: 9.2, 9.5_
  
  - [x] 14.4 Write property test for TTS error retry logic
    - **Property 25: TTS Error Retry Logic**
    - **Validates: Requirements 9.2**
  
  - [x] 14.5 Implement LLM error handling
    - Catch LLM service exceptions
    - Provide fallback message from error response templates
    - Offer retry or session termination
    - Log error with timestamp and session ID
    - _Requirements: 9.3, 9.5_
  
  - [x] 14.6 Write property test for LLM error fallback
    - **Property 26: LLM Error Fallback**
    - **Validates: Requirements 9.3**
  
  - [x] 14.7 Implement network disconnection handling
    - Detect network disconnection events
    - Log current session state snapshot
    - Clean up all session resources
    - _Requirements: 9.4, 9.5_
  
  - [x] 14.8 Write property test for network disconnection cleanup
    - **Property 27: Network Disconnection Cleanup**
    - **Validates: Requirements 9.4**
  
  - [x] 14.9 Write property test for error logging completeness
    - **Property 28: Error Logging Completeness**
    - **Validates: Requirements 9.5**
  
  - [x] 14.10 Write unit tests for error scenarios
    - Test STT failure with mock exception
    - Test TTS failure and retry logic
    - Test LLM failure with fallback message
    - Test network disconnection detection
    - Test error log format and content
    - _Requirements: 9.1, 9.2, 9.3, 9.4, 9.5_

- [ ] 15. Checkpoint - Ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.

- [x] 16. Implement initialization and service setup
  - [x] 16.1 Implement agent initialization
    - Create main initialization function to set up all services
    - Initialize STT service with LiveKit configuration
    - Initialize LLM service with LiveKit configuration
    - Initialize TTS service with LiveKit configuration
    - Load dummy loan data into LoanDataStore
    - Log successful initialization with ready status
    - _Requirements: 10.1, 10.2, 10.3_
  
  - [x] 16.2 Implement initialization error handling
    - Catch service initialization failures
    - Log initialization failures with service details
    - Prevent session connections if initialization fails
    - Provide clear error messages for missing API keys
    - _Requirements: 10.4_
  
  - [x] 16.3 Write property test for initialization failure handling
    - **Property 29: Initialization Failure Handling**
    - **Validates: Requirements 10.4**
  
  - [x] 16.4 Write unit tests for initialization
    - Test successful initialization of all services
    - Test initialization with missing API keys
    - Test initialization with invalid service configuration
    - Test dummy data loading
    - Test ready status logging
    - _Requirements: 10.1, 10.2, 10.3, 10.4_

- [x] 17. Implement LLM context and prompt engineering
  - [x] 17.1 Create LLM context builder
    - Implement method to build structured context for LLM as specified in design
    - Include system prompt defining agent role and behavior
    - Include conversation history with role labels (user/assistant)
    - Include customer data (name and loan record) when verified
    - Include current state and available actions
    - _Requirements: 2.2, 7.4_
  
  - [x] 17.2 Write unit tests for LLM context structure
    - Test context structure matches design specification
    - Test conversation history formatting
    - Test customer data inclusion only when verified
    - Test system prompt content
    - _Requirements: 2.2, 3.5_

- [x] 18. Create main entry point and LiveKit integration
  - [x] 18.1 Implement main entry point
    - Create `main.py` with entry point function
    - Set up LiveKit room connection handling
    - Instantiate VoiceAgent with initialized services
    - Handle incoming connections and route to agent
    - Add graceful shutdown handling
    - _Requirements: 1.1, 10.5_
  
  - [x] 18.2 Write integration tests with LiveKit
    - Test room connection establishment
    - Test audio stream handling
    - Test agent response to mock audio input
    - Test disconnection handling
    - _Requirements: 1.1, 1.3, 10.5_

- [x] 19. Implement Hypothesis test strategies
  - [x] 19.1 Create custom Hypothesis strategies
    - Implement `loan_record_strategy()` for generating valid loan records
    - Implement `customer_input_strategy()` for generating conversation inputs
    - Implement `customer_name_strategy()` for generating test names
    - Configure Hypothesis with minimum 100 iterations per test
    - _Requirements: All property tests_
  
  - [x] 19.2 Implement stateful property test for session lifecycle
    - Create `VoiceAgentStateMachine` class using Hypothesis RuleBasedStateMachine
    - Add rules for session start, identity verification, question handling, termination
    - Add invariants for valid session state
    - _Requirements: 1.2, 1.4, 3.1, 8.1_

- [x] 20. Final checkpoint - Ensure all tests pass
  - Run complete test suite with all unit tests and property tests
  - Verify all 29 correctness properties are implemented and passing
  - Ensure test coverage meets goals (>90% line coverage, >85% branch coverage)
  - Ensure all tests pass, ask the user if questions arise.

- [ ] 21. Create documentation and usage examples
  - [ ] 21.1 Create README with setup instructions
    - Document installation steps and dependencies
    - Provide instructions for setting up API keys in `.env`
    - Include example commands to run the agent
    - Document how to connect using LiveKit testing interfaces
    - _Requirements: 10.5_
  
  - [ ] 21.2 Create example usage script
    - Create example script demonstrating agent connection
    - Include sample conversation flow
    - Document expected behavior for each conversation stage
    - _Requirements: 10.5_

## Notes

- Tasks marked with `*` are optional and can be skipped for faster MVP
- Each task references specific requirements for traceability
- Property tests validate universal correctness properties from the design document
- Unit tests validate specific examples, edge cases, and integration points
- Checkpoints ensure incremental validation throughout implementation
- All 29 correctness properties from the design are included as property test tasks
- The implementation uses Python with LiveKit Agents SDK as specified in the design
- Testing uses Hypothesis framework for property-based testing with 100+ iterations per property
