"""
Voice Agent Core Module

This module contains the main VoiceAgent class that orchestrates
voice interactions for loan reminder functionality.
"""

from enum import Enum
from typing import Optional, List, Dict
from dataclasses import dataclass
from datetime import datetime, date
from decimal import Decimal
import logging

# Import data models
from data.loan_data import PaymentStatus
from src.voice_pipeline import STTError, TTSError, LLMError

logger = logging.getLogger(__name__)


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


@dataclass
class ConversationContext:
    """Maintains state and context for a session."""
    state: SessionState
    customer_name: Optional[str] = None
    loan_record: Optional['LoanRecord'] = None
    conversation_history: List[Dict[str, str]] = None
    last_activity: datetime = None
    verification_attempts: int = 0
    
    def __post_init__(self):
        if self.conversation_history is None:
            self.conversation_history = []
        if self.last_activity is None:
            self.last_activity = datetime.now()


class VoiceAgent:
    """Main agent orchestrating voice interactions."""
    
    # Valid state transitions as defined in the design document
    VALID_TRANSITIONS = {
        SessionState.INITIALIZING: {SessionState.GREETING},
        SessionState.GREETING: {SessionState.IDENTITY_VERIFICATION, SessionState.TERMINATING},
        SessionState.IDENTITY_VERIFICATION: {SessionState.VERIFIED, SessionState.IDENTITY_VERIFICATION, SessionState.TERMINATING},
        SessionState.VERIFIED: {SessionState.PROVIDING_INFO, SessionState.TERMINATING},
        SessionState.PROVIDING_INFO: {SessionState.ANSWERING_QUESTIONS, SessionState.TERMINATING},
        SessionState.ANSWERING_QUESTIONS: {SessionState.ANSWERING_QUESTIONS, SessionState.TERMINATING},
        SessionState.TERMINATING: {SessionState.ENDED},
        SessionState.ENDED: set()  # No transitions from ENDED state
    }
    
    def __init__(self, loan_data_store):
        """Initialize agent with loan data and services."""
        from src.voice_pipeline import VoicePipeline, InterruptionHandler
        
        self.loan_data_store = loan_data_store
        self.context = ConversationContext(state=SessionState.INITIALIZING)
        
        # Initialize VoicePipeline with LiveKit services (mocked for now)
        # In production, these would be actual LiveKit STT, LLM, TTS services
        self.voice_pipeline = VoicePipeline(
            stt_service=None,  # Will be initialized with actual LiveKit STT
            llm_service=None,  # Will be initialized with actual LiveKit LLM  
            tts_service=None   # Will be initialized with actual LiveKit TTS
        )
        
        # Initialize InterruptionHandler
        self.interruption_handler = InterruptionHandler(self.voice_pipeline)
        
        # Natural conversation flow settings
        self.pause_detection_threshold = 1.0  # 1 second minimum pause before responding
        self.last_customer_speech_end = None
        
        # Error response templates as defined in design
        self.error_responses = {
            "stt_failure": "I'm sorry, I didn't catch that. Could you please repeat?",
            "llm_failure": "I'm having trouble processing your request. Would you like to try again or end the call?",
            "tts_failure": "I'm experiencing technical difficulties with my voice output. Let me try again.",
            "identity_not_found": "I couldn't find a loan record under that name. Could you please verify your name or try again?",
            "network_error": "I'm sorry, we've lost connection. Please call back when you're ready.",
            "unknown_error": "I apologize, but I'm experiencing technical difficulties. Would you like to end the call?"
        }
        
        # Empathetic response templates for frustrated/confused customers
        self.empathetic_responses = {
            "frustration": [
                "I understand this can be frustrating. Let me help you with that.",
                "I can hear that you're frustrated, and I want to help make this easier for you.",
                "I'm sorry this is causing you stress. Let's work through this together."
            ],
            "confusion": [
                "I can see this might be confusing. Let me explain that more clearly.",
                "No worries if that wasn't clear - let me break it down for you.",
                "I understand that might be a bit unclear. Let me help clarify that."
            ],
            "general_negative": [
                "I'm here to help and want to make sure you get the information you need.",
                "I understand your concern. Let me see how I can assist you better.",
                "I appreciate your patience. Let me help resolve this for you."
            ]
        }
        
        # Clarification request templates
        self.clarification_templates = [
            "I want to make sure I understand correctly. Could you please clarify what you're asking about?",
            "I'm not quite sure I caught that. Could you rephrase your question for me?",
            "Just to be clear, are you asking about your loan information? Could you be more specific?",
            "I want to give you the right information. Could you help me understand what specifically you'd like to know?"
        ]
        
        logger.info("Voice agent initialized with VoicePipeline, InterruptionHandler, and natural conversation flow features")
    
    def validate_state_transition(self, from_state: SessionState, to_state: SessionState) -> bool:
        """Validate if a state transition is allowed."""
        valid_next_states = self.VALID_TRANSITIONS.get(from_state, set())
        return to_state in valid_next_states
    
    def transition_to_state(self, new_state: SessionState) -> bool:
        """Execute a state transition with validation."""
        current_state = self.context.state
        
        if not self.validate_state_transition(current_state, new_state):
            logger.warning(f"Invalid state transition from {current_state} to {new_state}")
            return False
        
        logger.info(f"State transition: {current_state} -> {new_state}")
        self.context.state = new_state
        self.context.last_activity = datetime.now()
        return True
    
    async def start_session(self, room) -> None:
        """Begin a new customer session."""
        logger.info("Starting new voice session")
        
        # Store room reference for session management
        self.room = room
        self.session_start_time = datetime.now()
        
        # Generate unique session ID for error tracking
        import uuid
        session_id = str(uuid.uuid4())[:8]
        
        # Set session ID on pipeline for error logging
        if hasattr(self, 'pipeline') and self.pipeline:
            self.pipeline.set_session_id(session_id)
        
        if not self.transition_to_state(SessionState.GREETING):
            logger.error("Failed to transition to GREETING state")
            return
            
        # Initialize ConversationContext for this session
        self.context = ConversationContext(
            state=SessionState.GREETING,
            last_activity=datetime.now()
        )
        
        # Generate and deliver greeting message with conversational language
        greeting_message = "Hi there! I'm your loan reminder agent, and I'm here to help you check your loan status. Could you tell me your name please?"
        
        # Add greeting to conversation history
        self.context.conversation_history.append({
            "role": "assistant",
            "content": greeting_message
        })
        
        # In production, this would use TTS to speak the greeting
        logger.info(f"Greeting delivered: {greeting_message}")
        
        # Transition to identity verification state
        self.transition_to_state(SessionState.IDENTITY_VERIFICATION)
        
    async def handle_audio_input(self, audio_stream) -> None:
        """
        Process audio input with STT error handling and recovery.
        
        Args:
            audio_stream: Raw audio input from customer
        """
        try:
            # Process audio through STT pipeline
            if hasattr(self, 'pipeline') and self.pipeline:
                text = await self.pipeline.process_audio(audio_stream)
                if text:
                    await self.handle_speech(text)
            else:
                logger.error("No pipeline available for audio processing")
                
        except STTError as e:
            # Log the STT error with timestamp and session ID
            timestamp = datetime.now().isoformat()
            session_id = getattr(self.pipeline, 'session_id', 'unknown') if hasattr(self, 'pipeline') else 'unknown'
            logger.error(f"[{timestamp}] STT Error - Session: {session_id}, Error: {str(e)}")
            
            # Generate retry request for customer to repeat (Requirement 9.1)
            retry_message = "I'm sorry, I didn't catch that. Could you please repeat what you said?"
            await self._send_response(retry_message)
            
        except Exception as e:
            # Handle unexpected errors
            timestamp = datetime.now().isoformat()
            session_id = getattr(self.pipeline, 'session_id', 'unknown') if hasattr(self, 'pipeline') else 'unknown'
            logger.error(f"[{timestamp}] Unexpected audio processing error - Session: {session_id}, Error: {str(e)}")
            
            # Provide generic error message
            error_message = "I'm having trouble processing your audio. Could you please try again?"
            await self._send_response(error_message)
        
    async def handle_llm_error(self, original_input: str) -> None:
        """
        Handle LLM service failures with fallback messages and options.
        
        Args:
            original_input: The original user input that caused the LLM error
        """
        # Log the LLM error with timestamp and session ID
        timestamp = datetime.now().isoformat()
        session_id = getattr(self.pipeline, 'session_id', 'unknown') if hasattr(self, 'pipeline') else 'unknown'
        logger.error(f"[{timestamp}] LLM Error handled - Session: {session_id}")
        
        # Provide fallback message and offer retry or session termination (Requirement 9.3)
        fallback_message = ("I'm having trouble understanding and responding to your request right now. "
                          "Would you like to try asking again, or would you prefer to end our call?")
        
        await self._send_response(fallback_message)
        
        # Add error context to conversation history
        self.context.conversation_history.append({
            "role": "system",
            "content": f"LLM Error: Failed to process input '{original_input[:50]}...'"
        })
    
    async def handle_network_disconnection(self, error_details: str = None) -> None:
        """
        Handle network disconnection events with state logging and resource cleanup.
        
        Args:
            error_details: Optional details about the disconnection error
            
        Requirements: 9.4, 9.5 - Network disconnection handling with logging and cleanup
        """
        # Log the network disconnection with timestamp and session ID
        timestamp = datetime.now().isoformat()
        session_id = getattr(self.pipeline, 'session_id', 'unknown') if hasattr(self, 'pipeline') else 'unknown'
        
        # Create session state snapshot for logging
        session_snapshot = {
            "session_id": session_id,
            "timestamp": timestamp,
            "current_state": self.context.state.value if self.context else "unknown",
            "customer_name": getattr(self.context, 'customer_name', None) if self.context else None,
            "verification_attempts": getattr(self.context, 'verification_attempts', 0) if self.context else 0,
            "conversation_length": len(self.context.conversation_history) if self.context and self.context.conversation_history else 0,
            "session_duration": None,
            "error_details": error_details or "Network disconnection detected"
        }
        
        # Calculate session duration if available
        if hasattr(self, 'session_start_time') and self.session_start_time:
            duration = datetime.now() - self.session_start_time
            session_snapshot["session_duration"] = str(duration)
        
        # Log the session state snapshot (Requirement 9.4)
        logger.error(f"[{timestamp}] Network Disconnection - Session: {session_id}")
        logger.info(f"Session state snapshot: {session_snapshot}")
        
        # Clean up all session resources (Requirement 9.4)
        try:
            await self._cleanup_session_resources()
            logger.info(f"[{timestamp}] Network disconnection cleanup completed - Session: {session_id}")
        except Exception as cleanup_error:
            logger.error(f"[{timestamp}] Error during network disconnection cleanup - Session: {session_id}, Error: {str(cleanup_error)}")
        
        # Force transition to ENDED state
        if self.context:
            self.context.state = SessionState.ENDED
            logger.info(f"[{timestamp}] Session state set to ENDED due to network disconnection - Session: {session_id}")
    
    def detect_network_disconnection(self) -> bool:
        """
        Detect network disconnection events.
        
        Returns:
            bool: True if network disconnection is detected
            
        Note: In production, this would integrate with LiveKit's connection monitoring.
        For testing, this method provides the interface for disconnection detection.
        """
        # In production implementation, this would:
        # 1. Check LiveKit room connection status
        # 2. Monitor WebRTC connection state
        # 3. Check for network interface changes
        # 4. Monitor ping/heartbeat responses
        
        # For now, return False as this is primarily for testing
        # Real disconnection handling would be triggered by LiveKit events
        return False
    async def handle_network_disconnection(self, error_details: str = None) -> None:
        """
        Handle network disconnection events with state logging and resource cleanup.

        Args:
            error_details: Optional details about the disconnection error

        Requirements: 9.4, 9.5 - Network disconnection handling with logging and cleanup
        """
        # Log the network disconnection with timestamp and session ID
        timestamp = datetime.now().isoformat()
        session_id = getattr(self.pipeline, 'session_id', 'unknown') if hasattr(self, 'pipeline') else 'unknown'

        # Create session state snapshot for logging
        session_snapshot = {
            "session_id": session_id,
            "timestamp": timestamp,
            "current_state": self.context.state.value if self.context else "unknown",
            "customer_name": getattr(self.context, 'customer_name', None) if self.context else None,
            "verification_attempts": getattr(self.context, 'verification_attempts', 0) if self.context else 0,
            "conversation_length": len(self.context.conversation_history) if self.context and self.context.conversation_history else 0,
            "session_duration": None,
            "error_details": error_details or "Network disconnection detected"
        }

        # Calculate session duration if available
        if hasattr(self, 'session_start_time') and self.session_start_time:
            duration = datetime.now() - self.session_start_time
            session_snapshot["session_duration"] = str(duration)

        # Log the session state snapshot (Requirement 9.4)
        logger.error(f"[{timestamp}] Network Disconnection - Session: {session_id}")
        logger.info(f"Session state snapshot: {session_snapshot}")

        # Clean up all session resources (Requirement 9.4)
        try:
            await self._cleanup_session_resources()
            logger.info(f"[{timestamp}] Network disconnection cleanup completed - Session: {session_id}")
        except Exception as cleanup_error:
            logger.error(f"[{timestamp}] Error during network disconnection cleanup - Session: {session_id}, Error: {str(cleanup_error)}")

        # Force transition to ENDED state
        if self.context:
            self.context.state = SessionState.ENDED
            logger.info(f"[{timestamp}] Session state set to ENDED due to network disconnection - Session: {session_id}")

    def detect_network_disconnection(self) -> bool:
        """
        Detect network disconnection events.

        Returns:
            bool: True if network disconnection is detected

        Note: In production, this would integrate with LiveKit's connection monitoring.
        For testing, this method provides the interface for disconnection detection.
        """
        # In production implementation, this would:
        # 1. Check LiveKit room connection status
        # 2. Monitor WebRTC connection state
        # 3. Check for network interface changes
        # 4. Monitor ping/heartbeat responses

        # For now, return False as this is primarily for testing
        # Real disconnection handling would be triggered by LiveKit events
        return False
        
    async def handle_speech(self, text: str) -> None:
        """
        Process transcribed customer speech based on current session state.
        Enhanced with natural conversation flow features.

        Args:
            text: Transcribed speech from the customer
        """
        logger.info(f"Processing customer speech in state {self.context.state}: {text[:50]}...")

        # Record when customer finished speaking for pause detection
        self.last_customer_speech_end = datetime.now()

        # Wait for natural pause before responding (Requirement 7.1)
        await self._wait_for_natural_pause()

        # Update last activity timestamp
        self.context.last_activity = datetime.now()

        # Check if input is ambiguous and needs clarification (check this first)
        if self._is_ambiguous_input(text):
            clarification_request = self._generate_clarification_request(text)
            await self._send_response(clarification_request)
            return

        # Check for emotional state and respond empathetically if needed
        emotion_detected = self._detect_customer_emotion(text)
        if emotion_detected:
            empathetic_response = self._generate_empathetic_response(emotion_detected)
            await self._send_response(empathetic_response)

        # Add customer input to conversation history
        self.context.conversation_history.append({
            "role": "user",
            "content": text
        })

        try:
            # Handle speech based on current state
            if self.context.state == SessionState.IDENTITY_VERIFICATION:
                # Customer is providing their name for verification
                await self.verify_identity(text)

            elif self.context.state == SessionState.VERIFIED:
                # Customer is verified, transition to providing loan info
                if self.transition_to_state(SessionState.PROVIDING_INFO):
                    await self.provide_loan_status()

            elif self.context.state in [SessionState.PROVIDING_INFO, SessionState.ANSWERING_QUESTIONS]:
                # Check if customer wants to end the session first
                if self._detect_termination_request(text):
                    await self._handle_customer_termination(text)
                else:
                    # Continue with question handling
                    await self.handle_question(text)

            else:
                logger.warning(f"Received speech in unexpected state: {self.context.state}")
                # Provide fallback response
                fallback_message = "I'm not sure how to help with that right now. Would you like to end the call?"
                await self._send_response(fallback_message)
                
        except LLMError as e:
            # Handle LLM service failures with fallback message and options (Requirement 9.3)
            await self.handle_llm_error(text)
            
        except Exception as e:
            # Handle unexpected errors
            timestamp = datetime.now().isoformat()
            session_id = getattr(self.pipeline, 'session_id', 'unknown') if hasattr(self, 'pipeline') else 'unknown'
            logger.error(f"[{timestamp}] Unexpected error in handle_speech - Session: {session_id}, Error: {str(e)}")
            
            # Provide generic error message
            error_message = "I'm experiencing technical difficulties. Would you like to try again or end the call?"
            await self._send_response(error_message)

    
    async def _wait_for_natural_pause(self) -> None:
        """
        Wait at least 1 second before responding to allow for natural speech patterns.
        Requirement 7.1: When a Customer pauses while speaking, THE Voice_Agent SHALL 
        wait at least 1 second before responding to allow for natural speech patterns.
        """
        if self.last_customer_speech_end:
            time_since_speech = datetime.now() - self.last_customer_speech_end
            remaining_pause = self.pause_detection_threshold - time_since_speech.total_seconds()
            
            if remaining_pause > 0:
                logger.info(f"Waiting {remaining_pause:.2f}s for natural pause")
                import asyncio
                await asyncio.sleep(remaining_pause)
    
    def _detect_customer_emotion(self, text: str) -> Optional[str]:
        """
        Detect emotional state from customer input.
        Returns emotion type if negative emotion detected, None otherwise.
        """
        text_lower = text.lower()
        
        # Frustration indicators
        frustration_keywords = [
            "frustrating", "annoying", "ridiculous", "stupid", "terrible", 
            "awful", "horrible", "this is crazy", "i can't believe", 
            "what the hell", "this sucks", "fed up", "sick of", "annoyed"
        ]
        
        # Confusion indicators  
        confusion_keywords = [
            "confused", "don't understand", "makes no sense", "unclear",
            "i don't get it", "huh", "can you explain", "i'm lost",
            "what do you mean"
        ]
        
        # General negative emotion indicators
        negative_keywords = [
            "upset", "angry", "worried", "concerned", "stressed", "stressing",
            "disappointed", "unhappy", "trouble", "problem"
        ]
        
        if any(keyword in text_lower for keyword in frustration_keywords):
            return "frustration"
        elif any(keyword in text_lower for keyword in confusion_keywords):
            return "confusion"
        elif any(keyword in text_lower for keyword in negative_keywords):
            return "general_negative"
        
        return None
    
    def _generate_empathetic_response(self, emotion_type: str) -> str:
        """
        Generate empathetic response based on detected emotion.
        Requirement 7.5: When a Customer expresses frustration or confusion, 
        THE Voice_Agent SHALL acknowledge the emotion and offer assistance.
        """
        import random
        responses = self.empathetic_responses.get(emotion_type, self.empathetic_responses["general_negative"])
        return random.choice(responses)
    
    def _is_ambiguous_input(self, text: str) -> bool:
        """
        Determine if customer input is ambiguous and needs clarification.
        """
        text_lower = text.lower().strip()
        
        # Very short responses that might be ambiguous
        if len(text_lower) <= 3:
            return True
        
        # Single word responses that aren't clear yes/no
        words = text_lower.split()
        if len(words) == 1 and words[0] not in ["yes", "no", "okay", "ok", "sure", "thanks", "goodbye", "bye"]:
            return True
        
        # Unclear pronouns without context (but not in questions)
        if not text_lower.startswith(("what", "how", "when", "where", "why")):
            ambiguous_patterns = [
                "that one", "this thing", "them", "those", "these"
            ]
            
            if any(pattern in text_lower for pattern in ambiguous_patterns) and len(words) <= 4:
                return True
        
        # Very short incomplete questions or statements
        if len(words) <= 2 and any(word in text_lower for word in ["what about", "how about", "can you", "will you"]):
            return True
        
        return False
    
    def _generate_clarification_request(self, original_text: str) -> str:
        """
        Generate clarification request for ambiguous input.
        Requirement 7.3: When a Customer provides an unclear response, 
        THE Voice_Agent SHALL ask for clarification before proceeding.
        """
        import random
        
        # Try to infer what they might be asking about
        text_lower = original_text.lower()
        possible_topics = []
        
        if any(word in text_lower for word in ["money", "amount", "dollar"]):
            possible_topics.append("your loan balance or payment amount")
        if any(word in text_lower for word in ["when", "date", "time"]):
            possible_topics.append("your payment due date")
        if any(word in text_lower for word in ["status", "current", "standing"]):
            possible_topics.append("your payment status")
        
        if possible_topics:
            topic = possible_topics[0]
            return f"Just to be clear, are you asking about {topic}? Could you be more specific?"
        else:
            return random.choice(self.clarification_templates)
    
    def _use_conversational_language(self, formal_text: str) -> str:
        """
        Convert formal/robotic language to conversational language.
        Requirement 7.4: THE Voice_Agent SHALL use conversational language 
        rather than robotic or overly formal phrasing.
        """
        # Replace formal phrases with conversational ones
        conversational_replacements = {
            "I am unable to": "I can't",
            "Please be advised that": "Just so you know,",
            "Your request has been processed": "I've taken care of that for you",
            "Thank you for your inquiry": "Thanks for asking",
            "I will assist you": "I'll help you",
            "Please provide": "Could you give me",
            "I require": "I need",
            "Your account indicates": "I can see that",
            "The system shows": "I'm showing",
            "Please note that": "Just to let you know,",
            "I apologize for any inconvenience": "Sorry about that",
            "Is there anything else I can assist you with": "Is there anything else I can help you with"
        }
        
        result = formal_text
        for formal, conversational in conversational_replacements.items():
            result = result.replace(formal, conversational)
        
        return result
        
    async def verify_identity(self, customer_name: str) -> bool:
        """
        Verify customer identity against loan records.
        
        Args:
            customer_name: The name provided by the customer
            
        Returns:
            bool: True if identity verified successfully, False otherwise
            
        Requirements: 3.2, 3.3, 3.4
        """
        logger.info(f"Verifying identity for: {customer_name}")
        
        # Increment verification attempts
        self.context.verification_attempts += 1
        
        # Look up customer in loan data store (case-insensitive, whitespace trimmed)
        loan_record = self.loan_data_store.find_by_name(customer_name.strip())
        
        if loan_record:
            # Successful verification - Requirements 3.3
            self.context.customer_name = loan_record.customer_name  # Use canonical name from record
            self.context.loan_record = loan_record
            
            # Add successful verification to conversation history
            success_message = f"Thank you, {loan_record.customer_name}. I've verified your identity and found your loan record."
            self.context.conversation_history.append({
                "role": "assistant",
                "content": success_message
            })
            
            if self.transition_to_state(SessionState.VERIFIED):
                logger.info(f"Identity verified for: {loan_record.customer_name}")
                return True
            else:
                logger.error("Failed to transition to VERIFIED state")
                return False
        else:
            # Failed verification - Requirements 3.4
            logger.info(f"Identity verification failed for: {customer_name} (attempt {self.context.verification_attempts}/3)")
            
            if self.context.verification_attempts >= 3:
                # Max attempts reached, offer termination
                max_attempts_message = (
                    "I'm sorry, but I couldn't verify your identity after 3 attempts. "
                    "For security reasons, I'll need to end this call. Please contact customer service "
                    "if you need assistance with your loan account."
                )
                self.context.conversation_history.append({
                    "role": "assistant",
                    "content": max_attempts_message
                })
                logger.info("Maximum verification attempts reached, offering termination")
                
                # Transition to terminating state
                self.transition_to_state(SessionState.TERMINATING)
                return False
            else:
                # Offer retry
                retry_message = (
                    f"I couldn't find a loan record under the name '{customer_name}'. "
                    f"Could you please verify your name or try again? "
                    f"You have {3 - self.context.verification_attempts} attempts remaining."
                )
                self.context.conversation_history.append({
                    "role": "assistant", 
                    "content": retry_message
                })
                logger.info(f"Offering retry - {3 - self.context.verification_attempts} attempts remaining")
                return False
        
    async def provide_loan_status(self) -> None:
        """Deliver loan information to verified customer."""
        logger.info("Providing loan status information")
        
        if not self.context or not self.context.loan_record:
            logger.error("Cannot provide loan status: no loan record available")
            return
            
        # Retrieve loan record
        loan_record = self.context.loan_record
        
        # Format loan information
        formatted_balance = self._format_currency(loan_record.current_balance)
        formatted_due_date = self._format_date_natural(loan_record.next_due_date)
        formatted_status = self._format_payment_status(loan_record.payment_status)
        
        # Create comprehensive loan status message
        status_message = (
            f"Here is your current loan status: "
            f"Your current balance is {formatted_balance}. "
            f"Your next payment is due on {formatted_due_date}. "
            f"Your payment status is {formatted_status}."
        )
        
        # Update conversation context
        self.context.conversation_history.append({
            "role": "assistant",
            "content": status_message
        })
        
        # Send the status message
        await self._send_response(status_message)
        
        # Transition to providing info state first, then offer continuation
        if self.transition_to_state(SessionState.PROVIDING_INFO):
            # Offer continuation after providing information (Requirement 8.2)
            await self._offer_continuation_after_info()
        
        logger.info("Loan status information provided successfully")
        
    def _format_currency(self, amount: Decimal) -> str:
        """Format currency values with proper decimal places."""
        return f"${amount:.2f}"
    
    def _format_date_natural(self, date_obj: date) -> str:
        """Format dates in natural language (e.g., 'February 15, 2024')."""
        return date_obj.strftime("%B %d, %Y")
    
    def _format_payment_status(self, status: PaymentStatus) -> str:
        """Format payment status enum to user-friendly text."""
        status_mapping = {
            PaymentStatus.CURRENT: "current and up to date",
            PaymentStatus.OVERDUE: "overdue",
            PaymentStatus.PAID_OFF: "paid off"
        }
        return status_mapping.get(status, "unknown")

    async def handle_question(self, question: str) -> None:
        """Process and respond to customer questions."""
        logger.info(f"Handling customer question: {question[:50]}...")

        if not self.context.loan_record:
            logger.warning("Question asked before identity verification")
            response = "I need to verify your identity first before I can answer questions about your loan. Could you please provide your name?"
            await self._send_response(response)
            return

        # Normalize question for processing
        question_lower = question.lower().strip()

        # Route to appropriate handler (check more specific questions first)
        if self._is_original_amount_question(question_lower):
            await self._handle_original_amount_question()
        elif self._is_status_question(question_lower):
            await self._handle_status_question()
        elif self._is_due_date_question(question_lower):
            await self._handle_due_date_question()
        elif self._is_balance_question(question_lower):
            await self._handle_balance_question()
        else:
            await self._handle_out_of_scope_question(question)

        # Update conversation history
        self.context.conversation_history.append({
            "role": "user",
            "content": question
        })

    def _is_balance_question(self, question: str) -> bool:
        """Check if question is about remaining balance."""
        # Exclude questions that are clearly about original amounts
        if any(word in question for word in ["original", "initial", "borrowed", "borrow"]):
            return False
            
        # Exclude questions that are clearly about status
        if any(phrase in question for phrase in ["payment status", "account status", "am i current", "up to date"]):
            return False
            
        balance_keywords = [
            "balance", "remaining", "owe", "left", "outstanding", 
            "current balance", "how much", "amount left", "still owe"
        ]
        return any(keyword in question for keyword in balance_keywords)

    def _is_due_date_question(self, question: str) -> bool:
        """Check if question is about due date."""
        # Check for specific phrases first to avoid conflicts
        specific_phrases = ["payment date", "due date", "next payment", "next due", "when do i need to pay", "when is my payment due"]
        if any(phrase in question for phrase in specific_phrases):
            return True
            
        # Check for other keywords only if not a status question
        if any(word in question for word in ["status", "current on", "up to date"]):
            return False
            
        due_date_keywords = ["due", "when", "date", "when is"]
        return any(keyword in question for keyword in due_date_keywords)

    def _is_status_question(self, question: str) -> bool:
        """Check if question is about payment status."""
        # Check for specific status phrases first
        status_phrases = ["payment status", "account status", "loan status", "current on my payments", "up to date on payments"]
        if any(phrase in question for phrase in status_phrases):
            return True
            
        # Check for status-specific patterns
        if "am i" in question and ("current" in question or "up to date" in question):
            return True
            
        status_keywords = ["status", "standing"]
        return any(keyword in question for keyword in status_keywords)

    def _is_original_amount_question(self, question: str) -> bool:
        """Check if question is about original loan amount."""
        original_keywords = [
            "original", "initial", "started", "borrowed", "loan amount",
            "original amount", "initial amount", "how much did i borrow"
        ]
        return any(keyword in question for keyword in original_keywords)

    async def _handle_balance_question(self) -> None:
        """Handle questions about remaining balance."""
        balance = self._format_currency(self.context.loan_record.current_balance)
        response = f"Your current remaining balance is {balance}."
        await self._send_response(response)
        logger.info(f"Provided balance information: {balance}")

    async def _handle_due_date_question(self) -> None:
        """Handle questions about next payment due date."""
        due_date = self._format_date_natural(self.context.loan_record.next_due_date)
        response = f"Your next payment is due on {due_date}."
        await self._send_response(response)
        logger.info(f"Provided due date information: {due_date}")

    async def _handle_status_question(self) -> None:
        """Handle questions about payment status."""
        status = self._format_payment_status(self.context.loan_record.payment_status)
        response = f"Your payment status is {status}."
        await self._send_response(response)
        logger.info(f"Provided status information: {status}")

    async def _handle_original_amount_question(self) -> None:
        """Handle questions about original loan amount."""
        original = self._format_currency(self.context.loan_record.original_amount)
        response = f"Your original loan amount was {original}."
        await self._send_response(response)
        logger.info(f"Provided original amount information: {original}")

    async def _handle_out_of_scope_question(self, question: str) -> None:
        """Handle questions that are out of scope."""
        response = ("I'm sorry, but I can only help with questions about your loan information. "
                   "I can tell you about your balance, due date, payment status, or original loan amount. "
                   "Would you like to ask about any of these, or would you prefer to end our conversation?")
        await self._send_response(response)
        logger.info(f"Handled out-of-scope question: {question[:50]}...")

    async def _send_response(self, response: str) -> None:
        """Send response to customer and update conversation history."""
        # Convert to conversational language before sending
        conversational_response = self._use_conversational_language(response)
        
        try:
            # Use TTS pipeline to synthesize speech
            if hasattr(self, 'pipeline') and self.pipeline:
                audio_stream = await self.pipeline.synthesize_speech(conversational_response)
                # In production, this would play the audio stream to the customer
                logger.info(f"Agent response synthesized: {conversational_response}")
            else:
                # Fallback if no pipeline available
                logger.info(f"Agent response (no TTS): {conversational_response}")
                
        except TTSError as e:
            # Log the TTS error with timestamp and session ID
            timestamp = datetime.now().isoformat()
            session_id = getattr(self.pipeline, 'session_id', 'unknown') if hasattr(self, 'pipeline') else 'unknown'
            logger.error(f"[{timestamp}] TTS Error in _send_response - Session: {session_id}, Error: {str(e)}")
            
            # Provide error message if TTS retry fails (Requirement 9.2)
            error_message = "I'm experiencing technical difficulties with my voice output. I apologize for the inconvenience."
            logger.error(f"TTS failed after retry: {error_message}")
            
            # Add error notification to conversation history
            self.context.conversation_history.append({
                "role": "system",
                "content": f"TTS Error: {error_message}"
            })
            
        except Exception as e:
            # Handle unexpected TTS errors
            timestamp = datetime.now().isoformat()
            session_id = getattr(self.pipeline, 'session_id', 'unknown') if hasattr(self, 'pipeline') else 'unknown'
            logger.error(f"[{timestamp}] Unexpected TTS error - Session: {session_id}, Error: {str(e)}")
            
            # Fallback to text-only response
            logger.info(f"Agent response (TTS failed): {conversational_response}")
        
        # Always update conversation history and activity timestamp
        self.context.conversation_history.append({
            "role": "assistant", 
            "content": conversational_response
        })
        self.context.last_activity = datetime.now()
        
    def _detect_termination_request(self, text: str) -> bool:
        """
        Detect if customer input contains termination keywords.
        
        Args:
            text: Customer input text
            
        Returns:
            bool: True if termination is requested
        """
        text_lower = text.lower().strip()
        
        # Comprehensive list of termination keywords and phrases
        termination_keywords = [
            'goodbye', 'bye', 'bye bye', 'good bye',
            'end call', 'end the call', 'hang up', 'disconnect',
            'that\'s all', 'that is all', 'i\'m done', 'im done',
            'thank you', 'thanks', 'thank you bye', 'thanks bye',
            'no more questions', 'nothing else', 'i\'m good', 'im good',
            'have a good day', 'see you later', 'talk to you later',
            'i need to go', 'gotta go', 'got to go'
        ]
        
        # Check for exact matches and partial matches
        for keyword in termination_keywords:
            if keyword in text_lower:
                return True
                
        # Check for patterns like "no" followed by termination context
        if text_lower in ['no', 'nope', 'no thanks', 'no thank you']:
            # This could be a response to "anything else?" question
            return True
            
        return False
    
    async def _handle_customer_termination(self, text: str) -> None:
        """
        Handle customer-initiated termination request.
        
        Args:
            text: Customer input that triggered termination
        """
        logger.info(f"Customer initiated termination: {text[:50]}...")
        
        # Confirm termination before proceeding (Requirement 8.1)
        confirmation_message = "I understand you'd like to end our call. Thank you for contacting us today!"
        await self._send_response(confirmation_message)
        
        # Proceed with session termination
        await self.end_session()
    
    async def _offer_continuation_after_info(self) -> None:
        """
        Offer continuation after providing loan information.
        Requirement 8.2: When the Voice_Agent has provided all requested information, 
        THE Voice_Agent SHALL ask if the Customer needs anything else before ending.
        """
        continuation_message = "Is there anything else I can help you with regarding your loan today?"
        await self._send_response(continuation_message)
        
        # Transition to answering questions state to handle response
        if self.context.state == SessionState.PROVIDING_INFO:
            self.transition_to_state(SessionState.ANSWERING_QUESTIONS)

    async def end_session(self) -> None:
        """Gracefully terminate the session."""
        logger.info("Ending voice session")
        
        # Transition to TERMINATING first, then to ENDED
        if self.context.state != SessionState.TERMINATING:
            if not self.transition_to_state(SessionState.TERMINATING):
                logger.error("Failed to transition to TERMINATING state")
                return
        
        # Deliver goodbye message with confirmation (Requirement 8.1)
        goodbye_message = "Thank you for using our loan reminder service. Your call is now ending. Have a great day!"
        self.context.conversation_history.append({
            "role": "assistant", 
            "content": goodbye_message
        })
        
        # In production, this would use TTS to speak the goodbye
        logger.info(f"Goodbye message delivered: {goodbye_message}")
        
        # Clean up resources
        await self._cleanup_session_resources()
        
        # Final transition to ENDED
        if not self.transition_to_state(SessionState.ENDED):
            logger.error("Failed to transition to ENDED state")
            return
            
        logger.info("Session ended successfully")
    
    async def _cleanup_session_resources(self) -> None:
        """
        Clean up all resources associated with the session.
        Requirement 8.3: When a Session is terminated, THE Voice_Agent SHALL 
        release all resources associated with that Session.
        """
        try:
            logger.info("Starting session resource cleanup")
            
            # Cancel any ongoing TTS output
            if hasattr(self, 'voice_pipeline') and self.voice_pipeline:
                self.voice_pipeline.cancel_current_speech()
                logger.info("Cancelled ongoing TTS output")
            
            # Reset interruption handler
            if hasattr(self, 'interruption_handler') and self.interruption_handler:
                self.interruption_handler.reset_speech_detection()
                logger.info("Reset interruption handler")
            
            # Clear timeout warning flag
            if hasattr(self, '_timeout_warning_sent'):
                delattr(self, '_timeout_warning_sent')
            
            # Log session statistics
            session_duration = None
            if hasattr(self, 'session_start_time'):
                session_duration = datetime.now() - self.session_start_time
                logger.info(f"Session duration: {session_duration}")
            
            # Log conversation statistics
            if self.context and self.context.conversation_history:
                message_count = len(self.context.conversation_history)
                logger.info(f"Total conversation messages: {message_count}")
            
            # Close room connection if exists
            if hasattr(self, 'room') and self.room:
                # In production, would properly close LiveKit room connection
                # await self.room.disconnect()
                self.room = None
                logger.info("Closed room connection")
            
            # Clear audio streams and buffers
            if hasattr(self, 'audio_streams'):
                self.audio_streams = None
                logger.info("Cleared audio streams")
            
            # Release STT, LLM, TTS service connections
            if hasattr(self, 'stt_service'):
                # In production: await self.stt_service.close()
                self.stt_service = None
                
            if hasattr(self, 'llm_service'):
                # In production: await self.llm_service.close()
                self.llm_service = None
                
            if hasattr(self, 'tts_service'):
                # In production: await self.tts_service.close()
                self.tts_service = None
                
            logger.info("Released service connections")
                
            logger.info("Session resources cleaned up successfully")
            
        except Exception as e:
            logger.error(f"Error during session cleanup: {e}")
            # Even if cleanup fails, we should continue with termination
    
    def check_session_timeout(self) -> bool:
        """Check if session has timed out and handle accordingly."""
        if not self.context.last_activity:
            return False
            
        time_since_activity = datetime.now() - self.context.last_activity
        
        # 30 second warning
        if time_since_activity.total_seconds() >= 30 and time_since_activity.total_seconds() < 40:
            if not hasattr(self, '_timeout_warning_sent'):
                self._send_timeout_warning()
                self._timeout_warning_sent = True
            return False
            
        # 40 second auto-terminate
        if time_since_activity.total_seconds() >= 40:
            logger.info("Session auto-terminating due to inactivity")
            # Schedule session termination
            return True
            
        return False
    
    def _send_timeout_warning(self) -> None:
        """Send timeout warning to customer."""
        warning_message = "Are you still there? I'll end our call in 10 seconds if I don't hear from you."
        self.context.conversation_history.append({
            "role": "assistant",
            "content": warning_message
        })
        # In production, would use TTS to speak this warning
        logger.info(f"Timeout warning sent: {warning_message}")

def _detect_termination_request(self, text: str) -> bool:
    """
    Detect if customer input contains termination keywords.

    Args:
        text: Customer input text

    Returns:
        bool: True if termination is requested
    """
    text_lower = text.lower().strip()

    # Comprehensive list of termination keywords and phrases
    termination_keywords = [
        'goodbye', 'bye', 'bye bye', 'good bye',
        'end call', 'end the call', 'hang up', 'disconnect',
        'that\'s all', 'that is all', 'i\'m done', 'im done',
        'thank you', 'thanks', 'thank you bye', 'thanks bye',
        'no more questions', 'nothing else', 'i\'m good', 'im good',
        'have a good day', 'see you later', 'talk to you later',
        'i need to go', 'gotta go', 'got to go'
    ]

    # Check for exact matches and partial matches
    for keyword in termination_keywords:
        if keyword in text_lower:
            return True

    # Check for patterns like "no" followed by termination context
    if text_lower in ['no', 'nope', 'no thanks', 'no thank you']:
        # This could be a response to "anything else?" question
        return True

    return False

async def _handle_customer_termination(self, text: str) -> None:
    """
    Handle customer-initiated termination request.

    Args:
        text: Customer input that triggered termination
    """
    logger.info(f"Customer initiated termination: {text[:50]}...")

    # Confirm termination before proceeding (Requirement 8.1)
    confirmation_message = "I understand you'd like to end our call. Thank you for contacting us today!"
    await self._send_response(confirmation_message)

    # Proceed with session termination
    await self.end_session()

async def _offer_continuation_after_info(self) -> None:
    """
    Offer continuation after providing loan information.
    Requirement 8.2: When the Voice_Agent has provided all requested information,
    THE Voice_Agent SHALL ask if the Customer needs anything else before ending.
    """
    continuation_message = "Is there anything else I can help you with regarding your loan today?"
    await self._send_response(continuation_message)

    # Transition to answering questions state to handle response
    if self.context.state == SessionState.PROVIDING_INFO:
        self.transition_to_state(SessionState.ANSWERING_QUESTIONS)

