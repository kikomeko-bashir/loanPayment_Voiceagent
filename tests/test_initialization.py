"""
Unit tests for agent initialization functionality.

This module contains unit tests for the AgentInitializer class and related
initialization functionality.
"""

import unittest
import asyncio
import os
import logging
from unittest.mock import patch, MagicMock, AsyncMock
from datetime import datetime

from src.agent_initialization import AgentInitializer, InitializationError, initialize_voice_agent
from data.loan_data import LoanDataStore
from src.voice_agent import VoiceAgent


class TestAgentInitializer(unittest.TestCase):
    """Unit tests for AgentInitializer class."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.initializer = AgentInitializer()
        
        # Mock environment variables for testing
        self.env_patcher = patch.dict(os.environ, {
            'LIVEKIT_API_KEY': 'test_livekit_key',
            'OPENAI_API_KEY': 'test_openai_key',
            'ELEVENLABS_API_KEY': 'test_elevenlabs_key'
        })
        self.env_patcher.start()
    
    def tearDown(self):
        """Clean up test fixtures."""
        self.env_patcher.stop()
    
    def test_successful_initialization_of_all_services(self):
        """
        Test successful initialization of all services.
        Requirements: 10.1, 10.2, 10.3
        """
        async def run_test():
            # Initialize agent
            agent = await self.initializer.initialize_agent()
            
            # Verify all services are initialized
            self.assertIsNotNone(self.initializer.stt_service)
            self.assertIsNotNone(self.initializer.llm_service)
            self.assertIsNotNone(self.initializer.tts_service)
            self.assertIsNotNone(self.initializer.loan_data_store)
            self.assertIsNotNone(self.initializer.voice_agent)
            
            # Verify agent is returned
            self.assertIsInstance(agent, VoiceAgent)
            self.assertEqual(agent, self.initializer.voice_agent)
            
            # Verify initialization status
            self.assertTrue(self.initializer.is_initialized)
            self.assertIsNotNone(self.initializer.initialization_time)
            
            # Verify connections are not prevented
            self.assertFalse(self.initializer.prevent_connections())
        
        asyncio.run(run_test())
    
    def test_initialization_with_missing_livekit_api_key(self):
        """
        Test initialization with missing LIVEKIT_API_KEY.
        Requirements: 10.4
        """
        async def run_test():
            # Remove LIVEKIT_API_KEY
            with patch.dict(os.environ, {}, clear=True):
                os.environ['OPENAI_API_KEY'] = 'test_openai_key'
                os.environ['ELEVENLABS_API_KEY'] = 'test_elevenlabs_key'
                
                # Attempt initialization - should fail
                with self.assertRaises(InitializationError) as context:
                    await self.initializer.initialize_agent()
                
                # Verify error message mentions missing API key
                error_message = str(context.exception)
                self.assertIn('LIVEKIT_API_KEY', error_message)
                
                # Verify initialization failed
                self.assertFalse(self.initializer.is_initialized)
                
                # Verify connections are prevented
                self.assertTrue(self.initializer.prevent_connections())
        
        asyncio.run(run_test())
    
    def test_initialization_with_missing_openai_api_key(self):
        """
        Test initialization with missing OPENAI_API_KEY.
        Requirements: 10.4
        """
        async def run_test():
            # Remove OPENAI_API_KEY
            with patch.dict(os.environ, {}, clear=True):
                os.environ['LIVEKIT_API_KEY'] = 'test_livekit_key'
                os.environ['ELEVENLABS_API_KEY'] = 'test_elevenlabs_key'
                
                # Attempt initialization - should fail
                with self.assertRaises(InitializationError) as context:
                    await self.initializer.initialize_agent()
                
                # Verify error message mentions missing API key
                error_message = str(context.exception)
                self.assertIn('OPENAI_API_KEY', error_message)
                
                # Verify initialization failed
                self.assertFalse(self.initializer.is_initialized)
        
        asyncio.run(run_test())
    
    def test_initialization_with_missing_elevenlabs_api_key(self):
        """
        Test initialization with missing ELEVENLABS_API_KEY.
        Requirements: 10.4
        """
        async def run_test():
            # Remove ELEVENLABS_API_KEY
            with patch.dict(os.environ, {}, clear=True):
                os.environ['LIVEKIT_API_KEY'] = 'test_livekit_key'
                os.environ['OPENAI_API_KEY'] = 'test_openai_key'
                
                # Attempt initialization - should fail
                with self.assertRaises(InitializationError) as context:
                    await self.initializer.initialize_agent()
                
                # Verify error message mentions missing API key
                error_message = str(context.exception)
                self.assertIn('ELEVENLABS_API_KEY', error_message)
                
                # Verify initialization failed
                self.assertFalse(self.initializer.is_initialized)
        
        asyncio.run(run_test())
    
    def test_initialization_with_invalid_service_configuration(self):
        """
        Test initialization with invalid service configuration.
        Requirements: 10.4
        """
        async def run_test():
            # Mock service initialization to fail
            with patch.object(self.initializer, '_initialize_stt_service', 
                            side_effect=Exception("Invalid STT configuration")):
                
                # Attempt initialization - should fail
                with self.assertRaises(InitializationError) as context:
                    await self.initializer.initialize_agent()
                
                # Verify error message contains service details
                error_message = str(context.exception)
                self.assertIn("STT", error_message)
                
                # Verify initialization failed
                self.assertFalse(self.initializer.is_initialized)
        
        asyncio.run(run_test())
    
    def test_dummy_data_loading(self):
        """
        Test dummy data loading during initialization.
        Requirements: 10.2
        """
        async def run_test():
            # Initialize agent
            await self.initializer.initialize_agent()
            
            # Verify loan data store is created and loaded
            self.assertIsNotNone(self.initializer.loan_data_store)
            self.assertIsInstance(self.initializer.loan_data_store, LoanDataStore)
            
            # Verify at least 5 records are loaded
            records = self.initializer.loan_data_store.get_all_records()
            self.assertGreaterEqual(len(records), 5)
            
            # Verify records have required fields
            for record in records:
                self.assertIsNotNone(record.customer_name)
                self.assertIsNotNone(record.original_amount)
                self.assertIsNotNone(record.current_balance)
                self.assertIsNotNone(record.next_due_date)
                self.assertIsNotNone(record.payment_status)
        
        asyncio.run(run_test())
    
    def test_ready_status_logging(self):
        """
        Test ready status logging after successful initialization.
        Requirements: 10.3
        """
        async def run_test():
            # Mock logger to capture log messages
            with patch('src.agent_initialization.logger') as mock_logger:
                # Initialize agent
                await self.initializer.initialize_agent()
                
                # Verify ready status was logged
                mock_logger.info.assert_called()
                
                # Check that one of the log calls contains "READY"
                log_calls = [call.args[0] for call in mock_logger.info.call_args_list]
                ready_logged = any("READY" in message for message in log_calls)
                self.assertTrue(ready_logged, "Ready status should be logged")
                
                # Verify initialization time was recorded
                self.assertIsNotNone(self.initializer.initialization_time)
                self.assertIsInstance(self.initializer.initialization_time, datetime)
        
        asyncio.run(run_test())
    
    def test_initialization_status_reporting(self):
        """
        Test initialization status reporting functionality.
        Requirements: 10.1, 10.2, 10.3
        """
        async def run_test():
            # Check status before initialization
            status_before = self.initializer.get_initialization_status()
            self.assertFalse(status_before["is_initialized"])
            self.assertIsNone(status_before["initialization_time"])
            
            # Initialize agent
            await self.initializer.initialize_agent()
            
            # Check status after initialization
            status_after = self.initializer.get_initialization_status()
            self.assertTrue(status_after["is_initialized"])
            self.assertIsNotNone(status_after["initialization_time"])
            
            # Verify all services are reported as initialized
            services = status_after["services"]
            self.assertTrue(services["stt_service"])
            self.assertTrue(services["llm_service"])
            self.assertTrue(services["tts_service"])
            self.assertTrue(services["loan_data_store"])
            self.assertTrue(services["voice_agent"])
        
        asyncio.run(run_test())
    
    def test_prevent_connections_when_not_initialized(self):
        """
        Test that connections are prevented when agent is not initialized.
        Requirements: 10.4
        """
        # Before initialization, connections should be prevented
        self.assertTrue(self.initializer.prevent_connections())
        
        async def run_test():
            # After successful initialization, connections should be allowed
            await self.initializer.initialize_agent()
            self.assertFalse(self.initializer.prevent_connections())
        
        asyncio.run(run_test())
    
    def test_initialization_error_logging(self):
        """
        Test that initialization errors are properly logged.
        Requirements: 10.4
        """
        async def run_test():
            # Mock logger to capture log messages
            with patch('src.agent_initialization.logger') as mock_logger:
                # Remove API key to cause failure
                with patch.dict(os.environ, {}, clear=True):
                    # Attempt initialization - should fail
                    with self.assertRaises(InitializationError):
                        await self.initializer.initialize_agent()
                    
                    # Verify error was logged
                    mock_logger.error.assert_called()
                    
                    # Check that error log contains service details
                    error_calls = [call.args[0] for call in mock_logger.error.call_args_list]
                    service_error_logged = any("SERVICE" in message for message in error_calls)
                    self.assertTrue(service_error_logged, "Service error should be logged")
        
        asyncio.run(run_test())


class TestInitializeVoiceAgentFunction(unittest.TestCase):
    """Unit tests for the convenience initialize_voice_agent function."""
    
    def setUp(self):
        """Set up test fixtures."""
        # Mock environment variables for testing
        self.env_patcher = patch.dict(os.environ, {
            'LIVEKIT_API_KEY': 'test_livekit_key',
            'OPENAI_API_KEY': 'test_openai_key',
            'ELEVENLABS_API_KEY': 'test_elevenlabs_key'
        })
        self.env_patcher.start()
    
    def tearDown(self):
        """Clean up test fixtures."""
        self.env_patcher.stop()
    
    def test_convenience_function_returns_initialized_agent(self):
        """
        Test that the convenience function returns a properly initialized agent.
        Requirements: 10.1, 10.2, 10.3
        """
        async def run_test():
            # Use convenience function
            agent = await initialize_voice_agent()
            
            # Verify agent is properly initialized
            self.assertIsInstance(agent, VoiceAgent)
            self.assertIsNotNone(agent.loan_data_store)
            self.assertIsNotNone(agent.voice_pipeline)
            self.assertIsNotNone(agent.interruption_handler)
        
        asyncio.run(run_test())
    
    def test_convenience_function_propagates_initialization_error(self):
        """
        Test that the convenience function propagates initialization errors.
        Requirements: 10.4
        """
        async def run_test():
            # Remove API key to cause failure
            with patch.dict(os.environ, {}, clear=True):
                # Attempt initialization - should fail
                with self.assertRaises(InitializationError):
                    await initialize_voice_agent()
        
        asyncio.run(run_test())


if __name__ == '__main__':
    unittest.main()