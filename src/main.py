#!/usr/bin/env python3
"""
Main entry point for the Loan Reminder Voice Agent

This module initializes and starts the voice agent with LiveKit integration.
"""

import asyncio
import logging
import os
import signal
import sys
from pathlib import Path

from dotenv import load_dotenv
import livekit
from livekit import agents, rtc
from livekit.agents import cli

from agent_initialization import initialize_voice_agent, InitializationError

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=getattr(logging, os.getenv('LOG_LEVEL', 'INFO')),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)


class VoiceAgentWorker(agents.JobProcess):
    """LiveKit worker that handles voice agent sessions."""
    
    def __init__(self):
        super().__init__(
            executor_type=agents.JobExecutorType.PROCESS,
            user_arguments=None,
            http_proxy=None
        )
        self.voice_agent = None
        self.shutdown_event = asyncio.Event()
    
    async def entrypoint(self, job: agents.JobContext):
        """Entry point for each LiveKit job/session."""
        logger.info(f"🎯 New session started: {job.room.name}")
        
        try:
            # Initialize voice agent if not already done
            if self.voice_agent is None:
                logger.info("🔧 Initializing voice agent for session...")
                self.voice_agent = await initialize_voice_agent()
                logger.info("✅ Voice agent initialized for session")
            
            # Start the voice agent session
            await self.voice_agent.start_session(job.room)
            
            # Keep the session alive until disconnection
            await self._handle_session(job)
            
        except InitializationError as e:
            logger.error(f"❌ Failed to initialize voice agent: {e}")
            await job.room.disconnect()
        except Exception as e:
            logger.error(f"❌ Session error: {e}")
            if self.voice_agent:
                await self.voice_agent.handle_network_disconnection(str(e))
        finally:
            logger.info(f"🔚 Session ended: {job.room.name}")
    
    async def _handle_session(self, job: agents.JobContext):
        """Handle the session lifecycle."""
        room = job.room
        
        # Set up event handlers
        @room.on("participant_connected")
        def on_participant_connected(participant: rtc.RemoteParticipant):
            logger.info(f"👤 Participant connected: {participant.identity}")
        
        @room.on("participant_disconnected")
        def on_participant_disconnected(participant: rtc.RemoteParticipant):
            logger.info(f"👋 Participant disconnected: {participant.identity}")
            self.shutdown_event.set()
        
        @room.on("track_published")
        def on_track_published(publication: rtc.RemoteTrackPublication, participant: rtc.RemoteParticipant):
            logger.info(f"🎵 Track published: {publication.kind} from {participant.identity}")
            if publication.kind == rtc.TrackKind.KIND_AUDIO:
                # Handle audio track for STT processing
                asyncio.create_task(self._handle_audio_track(publication))
        
        @room.on("disconnected")
        def on_disconnected():
            logger.info("🔌 Room disconnected")
            self.shutdown_event.set()
        
        # Wait for session to end
        try:
            await self.shutdown_event.wait()
        except asyncio.CancelledError:
            logger.info("🛑 Session cancelled")
        finally:
            if self.voice_agent:
                await self.voice_agent.end_session()
    
    async def _handle_audio_track(self, publication: rtc.RemoteTrackPublication):
        """Handle incoming audio track for speech processing."""
        try:
            track = await publication.track()
            if track and isinstance(track, rtc.RemoteAudioTrack):
                logger.debug("🎤 Processing audio track...")
                
                # Create audio stream for the voice agent
                audio_stream = rtc.AudioStream(track)
                
                # Process audio through the voice agent
                if self.voice_agent:
                    await self.voice_agent.handle_audio_input(audio_stream)
                    
        except Exception as e:
            logger.error(f"❌ Error handling audio track: {e}")


async def main():
    """Main entry point for the voice agent."""
    logger.info("🚀 Starting Loan Reminder Voice Agent...")
    
    # Validate required environment variables
    required_env_vars = ['LIVEKIT_URL', 'LIVEKIT_API_KEY', 'LIVEKIT_API_SECRET']
    missing_vars = [var for var in required_env_vars if not os.getenv(var)]
    
    if missing_vars:
        logger.error(f"❌ Missing required environment variables: {', '.join(missing_vars)}")
        logger.error("Please check your .env file and ensure all LiveKit configuration is set")
        sys.exit(1)
    
    # Set up graceful shutdown
    shutdown_event = asyncio.Event()
    
    def signal_handler(signum, frame):
        logger.info(f"🛑 Received signal {signum}, initiating graceful shutdown...")
        shutdown_event.set()
    
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    try:
        # Test initialization to catch errors early
        logger.info("🔧 Testing voice agent initialization...")
        test_agent = await initialize_voice_agent()
        logger.info("✅ Voice agent initialization test successful")
        
        # Create and start the LiveKit worker
        logger.info("🎯 Starting LiveKit worker...")
        worker = VoiceAgentWorker()
        
        # Start the worker using the CLI module
        await cli.run_app(worker)
        
        logger.info("✅ Voice agent worker started successfully")
        logger.info("🎯 Ready to accept LiveKit connections")
        
        # Wait for shutdown signal
        await shutdown_event.wait()
        
    except InitializationError as e:
        logger.error(f"❌ Failed to initialize voice agent: {e}")
        logger.error("Please check your API keys and service configuration")
        sys.exit(1)
    except Exception as e:
        logger.error(f"❌ Unexpected error: {e}")
        sys.exit(1)
    finally:
        logger.info("🛑 Voice agent shutdown complete")


if __name__ == "__main__":
    asyncio.run(main())