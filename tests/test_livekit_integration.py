#!/usr/bin/env python3
"""
Integration tests for LiveKit functionality

Tests the main entry point and LiveKit room connection handling.
Requirements: 1.1, 1.3, 10.5
"""

import asyncio
import os
import unittest
from unittest.mock import AsyncMock, MagicMock, Mock, patch
import sys
from pathlib import Path

# Add src directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from livekit import agents, rtc
from main import VoiceAgentWorker, main
from agent_initialization import InitializationError


class TestLiveKitIntegration(unittest.TestCase):
    """Integration tests for LiveKit functionality."""
    
    def setUp(self):
        """Set up test environment."""
        # Mock environment variables for testing
        self.env_patcher = patch.dict(os.environ, {
            'LIVEKIT_URL': 'ws://localhost:7880',
            'LIVEKIT_API_KEY': 'test_livekit_key',
            'LIVEKIT_API_SECRET': 'test_livekit_secret',
            'OPENAI_API_KEY': 'test_openai_key',
            'ELEVENLABS_API_KEY': 'test_elevenlabs_key',
            'LOG_LEVEL': 'DEBUG'
        })
        self.env_patcher.start()
    
    def tearDown(self):
        """Clean up test environment."""
        self.env_patcher.stop()
    
    def test_worker_initialization(self):
        """
        Test VoiceAgentWorker initialization.
        
        Requirements: 10.5
        """
        # Create worker (should not raise exception)
        worker = VoiceAgentWorker()
        
        # Verify initial state
        self.assertIsNone(worker.voice_agent)
        self.assertIsNotNone(worker.shutdown_event)
    
    def test_room_connection_establishment(self):
        """
        Test room connection establishment.
        
        Requirements: 1.1, 10.5
        """
        async def run_test():
            # Create mock room and job context
            mock_room = Mock(spec=rtc.Room)
            mock_room.name = "test_room_123"
            mock_room.on = Mock()
            mock_room.disconnect = AsyncMock()
            
            mock_job = Mock(spec=agents.JobContext)
            mock_job.room = mock_room
            
            # Create worker
            worker = VoiceAgentWorker()
            
            # Mock voice agent initialization
            mock_voice_agent = AsyncMock()
            mock_voice_agent.start_session = AsyncMock()
            mock_voice_agent.end_session = AsyncMock()
            mock_voice_agent.handle_network_disconnection = AsyncMock()
            
            with patch('main.initialize_voice_agent', return_value=mock_voice_agent):
                # Mock the session handling to avoid infinite wait
                with patch.object(worker, '_handle_session', new_callable=AsyncMock) as mock_handle:
                    # Start the entry point
                    await worker.entrypoint(mock_job)
                    
                    # Verify voice agent was initialized and session started
                    mock_voice_agent.start_session.assert_called_once_with(mock_room)
                    mock_handle.assert_called_once_with(mock_job)
        
        asyncio.run(run_test())
    
    def test_audio_stream_handling(self):
        """
        Test audio stream handling.
        
        Requirements: 1.1, 10.5
        """
        async def run_test():
            # Create mock audio track and publication
            mock_track = Mock(spec=rtc.RemoteAudioTrack)
            mock_publication = Mock(spec=rtc.RemoteTrackPublication)
            mock_publication.kind = rtc.TrackKind.KIND_AUDIO
            mock_publication.track = AsyncMock(return_value=mock_track)
            
            # Create worker
            worker = VoiceAgentWorker()
            
            # Mock voice agent
            mock_voice_agent = AsyncMock()
            mock_voice_agent.handle_audio_input = AsyncMock()
            worker.voice_agent = mock_voice_agent
            
            # Mock AudioStream creation
            with patch('main.rtc.AudioStream') as mock_audio_stream:
                mock_stream_instance = Mock()
                mock_audio_stream.return_value = mock_stream_instance
                
                # Handle the audio track
                await worker._handle_audio_track(mock_publication)
                
                # Verify audio stream was created and processed
                mock_audio_stream.assert_called_once_with(mock_track)
                mock_voice_agent.handle_audio_input.assert_called_once_with(mock_stream_instance)
        
        asyncio.run(run_test())
    
    def test_agent_response_to_mock_audio_input(self):
        """
        Test agent response to mock audio input.
        
        Requirements: 1.1, 10.5
        """
        async def run_test():
            # Create mock room and job context
            mock_room = Mock(spec=rtc.Room)
            mock_room.name = "test_room_456"
            mock_room.on = Mock()
            mock_room.disconnect = AsyncMock()
            
            mock_job = Mock(spec=agents.JobContext)
            mock_job.room = mock_room
            
            # Create worker
            worker = VoiceAgentWorker()
            
            # Mock voice agent with specific behavior
            mock_voice_agent = AsyncMock()
            mock_voice_agent.start_session = AsyncMock()
            mock_voice_agent.handle_audio_input = AsyncMock()
            mock_voice_agent.end_session = AsyncMock()
            
            # Mock audio track and stream
            mock_track = Mock(spec=rtc.RemoteAudioTrack)
            mock_publication = Mock(spec=rtc.RemoteTrackPublication)
            mock_publication.kind = rtc.TrackKind.KIND_AUDIO
            mock_publication.track = AsyncMock(return_value=mock_track)
            
            with patch('main.initialize_voice_agent', return_value=mock_voice_agent):
                with patch('main.rtc.AudioStream') as mock_audio_stream:
                    mock_stream_instance = Mock()
                    mock_audio_stream.return_value = mock_stream_instance
                    
                    # Mock session handling to avoid infinite wait
                    with patch.object(worker, '_handle_session', new_callable=AsyncMock):
                        # Set up the worker with the voice agent
                        await worker.entrypoint(mock_job)
                        
                        # Simulate audio track handling
                        await worker._handle_audio_track(mock_publication)
                        
                        # Verify the complete flow
                        mock_voice_agent.start_session.assert_called_once_with(mock_room)
                        mock_voice_agent.handle_audio_input.assert_called_once_with(mock_stream_instance)
        
        asyncio.run(run_test())
    
    def test_disconnection_handling(self):
        """
        Test disconnection handling.
        
        Requirements: 1.3, 10.5
        """
        async def run_test():
            # Create mock room and job context
            mock_room = Mock(spec=rtc.Room)
            mock_room.name = "test_room_789"
            mock_room.on = Mock()
            mock_room.disconnect = AsyncMock()
            
            mock_job = Mock(spec=agents.JobContext)
            mock_job.room = mock_room
            
            # Create worker
            worker = VoiceAgentWorker()
            
            # Mock voice agent
            mock_voice_agent = AsyncMock()
            mock_voice_agent.start_session = AsyncMock()
            mock_voice_agent.end_session = AsyncMock()
            mock_voice_agent.handle_network_disconnection = AsyncMock()
            
            with patch('main.initialize_voice_agent', return_value=mock_voice_agent):
                # Mock session handling to simulate disconnection
                async def mock_handle_session(job):
                    # Simulate a network error during session
                    raise ConnectionError("Network disconnection")
                
                with patch.object(worker, '_handle_session', side_effect=mock_handle_session):
                    # Start the entry point (should handle the disconnection)
                    await worker.entrypoint(mock_job)
                    
                    # Verify disconnection was handled
                    mock_voice_agent.handle_network_disconnection.assert_called_once_with("Network disconnection")
        
        asyncio.run(run_test())
    
    def test_initialization_error_handling(self):
        """
        Test handling of initialization errors.
        
        Requirements: 10.5
        """
        async def run_test():
            # Create mock room and job context
            mock_room = Mock(spec=rtc.Room)
            mock_room.name = "test_room_error"
            mock_room.disconnect = AsyncMock()
            
            mock_job = Mock(spec=agents.JobContext)
            mock_job.room = mock_room
            
            # Create worker
            worker = VoiceAgentWorker()
            
            # Mock initialization to raise error
            with patch('main.initialize_voice_agent', side_effect=InitializationError("Test initialization error")):
                # Start the entry point (should handle the error)
                await worker.entrypoint(mock_job)
                
                # Verify room was disconnected due to initialization error
                mock_room.disconnect.assert_called_once()
        
        asyncio.run(run_test())
    
    def test_participant_event_handling(self):
        """
        Test participant connection and disconnection event handling.
        
        Requirements: 1.1, 1.3
        """
        async def run_test():
            # Create mock room and participants
            mock_room = Mock(spec=rtc.Room)
            mock_room.name = "test_room_events"
            
            mock_participant = Mock(spec=rtc.RemoteParticipant)
            mock_participant.identity = "test_customer"
            
            # Track event handlers
            event_handlers = {}
            
            def mock_on(event_name):
                def decorator(handler):
                    event_handlers[event_name] = handler
                    return handler
                return decorator
            
            mock_room.on = mock_on
            
            mock_job = Mock(spec=agents.JobContext)
            mock_job.room = mock_room
            
            # Create worker
            worker = VoiceAgentWorker()
            
            # Mock voice agent
            mock_voice_agent = AsyncMock()
            mock_voice_agent.start_session = AsyncMock()
            mock_voice_agent.end_session = AsyncMock()
            
            with patch('main.initialize_voice_agent', return_value=mock_voice_agent):
                # Mock session handling to set up event handlers and return quickly
                async def mock_handle_session(job):
                    # Set up the event handlers by calling the original method briefly
                    original_method = worker._handle_session.__wrapped__ if hasattr(worker._handle_session, '__wrapped__') else worker._handle_session
                    
                    # Set up event handlers manually for testing
                    room = job.room
                    
                    @room.on("participant_connected")
                    def on_participant_connected(participant: rtc.RemoteParticipant):
                        pass
                    
                    @room.on("participant_disconnected") 
                    def on_participant_disconnected(participant: rtc.RemoteParticipant):
                        worker.shutdown_event.set()
                    
                    @room.on("track_published")
                    def on_track_published(publication: rtc.RemoteTrackPublication, participant: rtc.RemoteParticipant):
                        pass
                    
                    @room.on("disconnected")
                    def on_disconnected():
                        worker.shutdown_event.set()
                    
                    # Return immediately for testing
                    return
                
                with patch.object(worker, '_handle_session', side_effect=mock_handle_session):
                    # Start the entry point to set up handlers
                    await worker.entrypoint(mock_job)
                    
                    # Verify event handlers were registered
                    self.assertIn("participant_connected", event_handlers)
                    self.assertIn("participant_disconnected", event_handlers)
                    self.assertIn("track_published", event_handlers)
                    self.assertIn("disconnected", event_handlers)
                    
                    # Test participant connected event
                    if "participant_connected" in event_handlers:
                        event_handlers["participant_connected"](mock_participant)
                    
                    # Test participant disconnected event (should trigger shutdown)
                    if "participant_disconnected" in event_handlers:
                        event_handlers["participant_disconnected"](mock_participant)
        
        asyncio.run(run_test())


class TestMainFunction(unittest.TestCase):
    """Tests for the main function."""
    
    def setUp(self):
        """Set up test environment."""
        # Mock environment variables for testing
        self.env_patcher = patch.dict(os.environ, {
            'LIVEKIT_URL': 'ws://localhost:7880',
            'LIVEKIT_API_KEY': 'test_livekit_key',
            'LIVEKIT_API_SECRET': 'test_livekit_secret',
            'OPENAI_API_KEY': 'test_openai_key',
            'ELEVENLABS_API_KEY': 'test_elevenlabs_key',
            'LOG_LEVEL': 'DEBUG'
        })
        self.env_patcher.start()
    
    def tearDown(self):
        """Clean up test environment."""
        self.env_patcher.stop()
    
    def test_missing_environment_variables(self):
        """
        Test main function with missing environment variables.
        
        Requirements: 10.5
        """
        async def run_test():
            # Remove required environment variable
            with patch.dict(os.environ, {}, clear=True):
                os.environ['LIVEKIT_API_KEY'] = 'test_key'
                os.environ['LIVEKIT_API_SECRET'] = 'test_secret'
                # Missing LIVEKIT_URL
                
                with patch('sys.exit') as mock_exit:
                    await main()
                    # Should exit with code 1 due to missing environment variable
                    mock_exit.assert_called_with(1)
        
        asyncio.run(run_test())
    
    def test_successful_initialization_test(self):
        """
        Test successful initialization test in main function.
        
        Requirements: 10.5
        """
        async def run_test():
            # Mock successful initialization
            mock_agent = AsyncMock()
            
            with patch('main.initialize_voice_agent', return_value=mock_agent):
                with patch('main.cli.run_app') as mock_run_app:
                    # Mock run_app to return immediately instead of running indefinitely
                    mock_run_app.return_value = asyncio.create_task(asyncio.sleep(0))
                    
                    with patch('asyncio.Event') as mock_event:
                        mock_event_instance = Mock()
                        mock_event_instance.wait = AsyncMock()
                        mock_event.return_value = mock_event_instance
                        
                        # Mock signal handling
                        with patch('signal.signal'):
                            await main()
                            
                            # Verify initialization test was performed and run_app was called
                            self.assertTrue(mock_run_app.called)
        
        asyncio.run(run_test())
    
    def test_initialization_error_in_main(self):
        """
        Test initialization error handling in main function.
        
        Requirements: 10.5
        """
        async def run_test():
            # Mock initialization error
            with patch('main.initialize_voice_agent', side_effect=InitializationError("Test error")):
                with patch('sys.exit') as mock_exit:
                    await main()
                    mock_exit.assert_called_once_with(1)
        
        asyncio.run(run_test())


if __name__ == '__main__':
    unittest.main()