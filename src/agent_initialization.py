"""
Agent Initialization Module

This module contains the main initialization function to set up all services
for the loan reminder voice agent.
"""

import logging
import os
from datetime import datetime
from typing import Optional, Any

from data.loan_data import LoanDataStore
from src.voice_agent import VoiceAgent
from src.voice_pipeline import VoicePipeline, InterruptionHandler

logger = logging.getLogger(__name__)


class InitializationError(Exception):
    """Exception raised when agent initialization fails."""
    pass


class AgentInitializer:
    """Handles initialization and service setup for the voice agent."""
    
    def __init__(self):
        """Initialize the agent initializer."""
        self.stt_service: Optional[Any] = None
        self.llm_service: Optional[Any] = None
        self.tts_service: Optional[Any] = None
        self.loan_data_store: Optional[LoanDataStore] = None
        self.voice_agent: Optional[VoiceAgent] = None
        self.initialization_time: Optional[datetime] = None
        self.is_initialized = False
        
    async def initialize_agent(self) -> VoiceAgent:
        """
        Main initialization function to set up all services.
        
        Returns:
            VoiceAgent: Fully initialized voice agent ready for sessions
            
        Raises:
            InitializationError: If any service fails to initialize
            
        Requirements: 10.1, 10.2, 10.3, 10.4
        """
        logger.info("Starting voice agent initialization...")
        self.initialization_time = datetime.now()
        
        try:
            # Initialize STT service with LiveKit configuration (Requirement 10.1)
            await self._initialize_stt_service()
            
            # Initialize LLM service with LiveKit configuration (Requirement 10.1)
            await self._initialize_llm_service()
            
            # Initialize TTS service with LiveKit configuration (Requirement 10.1)
            await self._initialize_tts_service()
            
            # Load dummy loan data into LoanDataStore (Requirement 10.2)
            self._load_loan_data()
            
            # Create and configure voice agent
            self._create_voice_agent()
            
            # Mark as successfully initialized
            self.is_initialized = True
            
            # Log successful initialization with ready status (Requirement 10.3)
            duration = datetime.now() - self.initialization_time
            logger.info(f"Voice agent initialization completed successfully in {duration.total_seconds():.2f}s - READY")
            
            return self.voice_agent
            
        except InitializationError:
            # Re-raise InitializationError as-is (already logged by individual methods)
            self.is_initialized = False
            raise
        except Exception as e:
            # Catch service initialization failures and log with service details (Requirement 10.4)
            error_msg = f"Unexpected error during agent initialization: {str(e)}"
            logger.error(f"INITIALIZATION FAILURE: {error_msg}")
            self.is_initialized = False
            raise InitializationError(error_msg) from e
    
    async def _initialize_stt_service(self) -> None:
        """Initialize STT service with LiveKit configuration."""
        try:
            logger.info("Initializing STT service...")
            
            # Check for required API keys and provide clear error messages (Requirement 10.4)
            livekit_api_key = os.getenv('LIVEKIT_API_KEY')
            if not livekit_api_key:
                error_msg = "Missing LIVEKIT_API_KEY environment variable - STT service cannot be initialized"
                logger.error(f"STT SERVICE INITIALIZATION FAILED: {error_msg}")
                raise InitializationError(error_msg)
            
            # In production, this would initialize actual LiveKit STT service
            # For now, we'll create a mock service for testing
            self.stt_service = MockSTTService()
            
            logger.info("STT service initialized successfully")
            
        except InitializationError:
            # Re-raise InitializationError as-is
            raise
        except Exception as e:
            error_msg = f"STT service initialization failed: {str(e)}"
            logger.error(f"STT SERVICE INITIALIZATION FAILED: {error_msg}")
            raise InitializationError(error_msg) from e
    
    async def _initialize_llm_service(self) -> None:
        """Initialize LLM service with LiveKit configuration."""
        try:
            logger.info("Initializing LLM service...")
            
            # Check for required API keys and provide clear error messages (Requirement 10.4)
            openai_api_key = os.getenv('OPENAI_API_KEY')
            if not openai_api_key:
                error_msg = "Missing OPENAI_API_KEY environment variable - LLM service cannot be initialized"
                logger.error(f"LLM SERVICE INITIALIZATION FAILED: {error_msg}")
                raise InitializationError(error_msg)
            
            # In production, this would initialize actual LiveKit LLM service
            # For now, we'll create a mock service for testing
            self.llm_service = MockLLMService()
            
            logger.info("LLM service initialized successfully")
            
        except InitializationError:
            # Re-raise InitializationError as-is
            raise
        except Exception as e:
            error_msg = f"LLM service initialization failed: {str(e)}"
            logger.error(f"LLM SERVICE INITIALIZATION FAILED: {error_msg}")
            raise InitializationError(error_msg) from e
    
    async def _initialize_tts_service(self) -> None:
        """Initialize TTS service with LiveKit configuration."""
        try:
            logger.info("Initializing TTS service...")
            
            # Check for required API keys and provide clear error messages (Requirement 10.4)
            elevenlabs_api_key = os.getenv('ELEVENLABS_API_KEY')
            if not elevenlabs_api_key:
                error_msg = "Missing ELEVENLABS_API_KEY environment variable - TTS service cannot be initialized"
                logger.error(f"TTS SERVICE INITIALIZATION FAILED: {error_msg}")
                raise InitializationError(error_msg)
            
            # In production, this would initialize actual LiveKit TTS service
            # For now, we'll create a mock service for testing
            self.tts_service = MockTTSService()
            
            logger.info("TTS service initialized successfully")
            
        except InitializationError:
            # Re-raise InitializationError as-is
            raise
        except Exception as e:
            error_msg = f"TTS service initialization failed: {str(e)}"
            logger.error(f"TTS SERVICE INITIALIZATION FAILED: {error_msg}")
            raise InitializationError(error_msg) from e
    
    def _load_loan_data(self) -> None:
        """Load dummy loan data into LoanDataStore (Requirement 10.2)."""
        try:
            logger.info("Loading dummy loan data...")
            
            # Initialize LoanDataStore with dummy data
            self.loan_data_store = LoanDataStore()
            
            # Verify data was loaded
            records = self.loan_data_store.get_all_records()
            if len(records) < 5:
                error_msg = f"Expected at least 5 loan records, got {len(records)}"
                logger.error(f"LOAN DATA LOADING FAILED: {error_msg}")
                raise InitializationError(error_msg)
            
            logger.info(f"Successfully loaded {len(records)} loan records")
            
        except InitializationError:
            # Re-raise InitializationError as-is
            raise
        except Exception as e:
            error_msg = f"Failed to load loan data: {str(e)}"
            logger.error(f"LOAN DATA LOADING FAILED: {error_msg}")
            raise InitializationError(error_msg) from e
    
    def _create_voice_agent(self) -> None:
        """Create and configure the voice agent."""
        try:
            logger.info("Creating voice agent...")
            
            # Create voice agent with loan data store
            self.voice_agent = VoiceAgent(self.loan_data_store)
            
            # Initialize voice pipeline with services
            voice_pipeline = VoicePipeline(
                stt_service=self.stt_service,
                llm_service=self.llm_service,
                tts_service=self.tts_service
            )
            
            # Replace the mock pipeline with the real one
            self.voice_agent.voice_pipeline = voice_pipeline
            
            # Initialize interruption handler with the real pipeline
            self.voice_agent.interruption_handler = InterruptionHandler(voice_pipeline)
            
            logger.info("Voice agent created successfully")
            
        except Exception as e:
            error_msg = f"Failed to create voice agent: {str(e)}"
            logger.error(f"VOICE AGENT CREATION FAILED: {error_msg}")
            raise InitializationError(error_msg) from e
    
    def prevent_connections(self) -> bool:
        """
        Check if connections should be prevented due to initialization failure.
        
        Returns:
            bool: True if connections should be prevented, False if ready
            
        Requirements: 10.4 - Prevent session connections if initialization fails
        """
        if not self.is_initialized:
            logger.warning("Preventing session connections - agent not properly initialized")
            return True
        return False
    
    def get_initialization_status(self) -> dict:
        """
        Get detailed initialization status for monitoring.
        
        Returns:
            dict: Status information including services and timing
        """
        return {
            "is_initialized": self.is_initialized,
            "initialization_time": self.initialization_time.isoformat() if self.initialization_time else None,
            "services": {
                "stt_service": self.stt_service is not None,
                "llm_service": self.llm_service is not None,
                "tts_service": self.tts_service is not None,
                "loan_data_store": self.loan_data_store is not None,
                "voice_agent": self.voice_agent is not None
            }
        }


# Mock services for testing (in production, these would be actual LiveKit services)

class MockSTTService:
    """Mock STT service for testing."""
    
    async def transcribe(self, audio_stream) -> str:
        """Mock transcription method."""
        return "Mock transcription"
    
    async def process(self, audio_stream) -> str:
        """Alternative interface for transcription."""
        return await self.transcribe(audio_stream)


class MockLLMService:
    """Mock LLM service for testing."""
    
    async def generate(self, context: dict) -> str:
        """Mock response generation method."""
        return "Mock LLM response"
    
    async def process(self, context: dict) -> str:
        """Alternative interface for generation."""
        return await self.generate(context)


class MockTTSService:
    """Mock TTS service for testing."""
    
    async def synthesize(self, text: str) -> bytes:
        """Mock speech synthesis method."""
        return b"Mock audio data"
    
    async def process(self, text: str) -> bytes:
        """Alternative interface for synthesis."""
        return await self.synthesize(text)


# Convenience function for simple initialization
async def initialize_voice_agent() -> VoiceAgent:
    """
    Convenience function to initialize a voice agent with all services.
    
    Returns:
        VoiceAgent: Fully initialized voice agent
        
    Raises:
        InitializationError: If initialization fails
    """
    initializer = AgentInitializer()
    return await initializer.initialize_agent()