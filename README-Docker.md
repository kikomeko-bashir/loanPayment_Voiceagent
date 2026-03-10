# Docker Setup for Loan Reminder Voice Agent

This guide explains how to run the Loan Reminder Voice Agent using Docker containers.

## Prerequisites

- Docker Desktop installed and running
- Docker Compose (included with Docker Desktop)
- API keys for AI services (OpenAI, Anthropic, Azure, etc.)

## Quick Start

1. **Clone and navigate to the project directory**
2. **Set up environment variables:**
   ```bash
   # Copy the template
   cp .env.template .env
   
   # Edit .env with your API keys
   # At minimum, you need:
   # - LIVEKIT_API_KEY and LIVEKIT_API_SECRET
   # - At least one STT service API key (e.g., OPENAI_API_KEY)
   # - At least one LLM service API key (e.g., OPENAI_API_KEY or ANTHROPIC_API_KEY)
   # - At least one TTS service API key (e.g., OPENAI_API_KEY or ELEVENLABS_API_KEY)
   ```

3. **Start the services:**
   ```bash
   # Production mode
   docker-compose up --build -d
   
   # OR Development mode (with hot reloading)
   docker-compose -f docker-compose.dev.yml up --build -d
   ```

4. **Access the services:**
   - LiveKit server: http://localhost:7880
   - Voice agent: Connected to LiveKit and ready for calls

## Using the Setup Scripts

### Windows
```cmd
# Start production environment
scripts\docker-setup.bat start

# Start development environment
scripts\docker-setup.bat start dev

# View logs
scripts\docker-setup.bat logs

# Stop services
scripts\docker-setup.bat stop

# Run tests
scripts\docker-setup.bat test
```

### Linux/macOS
```bash
# Make script executable (Linux/macOS only)
chmod +x scripts/docker-setup.sh

# Start production environment
./scripts/docker-setup.sh start

# Start development environment
./scripts/docker-setup.sh start dev

# View logs
./scripts/docker-setup.sh logs

# Stop services
./scripts/docker-setup.sh stop

# Run tests
./scripts/docker-setup.sh test
```

## Configuration

### Environment Variables

The system requires several environment variables. Copy `.env.template` to `.env` and configure:

#### Required LiveKit Configuration
```env
LIVEKIT_URL=ws://localhost:7880
LIVEKIT_API_KEY=your_api_key_here
LIVEKIT_API_SECRET=your_api_secret_here
```

#### AI Service Configuration (choose at least one for each service type)

**Speech-to-Text (STT):**
- OpenAI Whisper: `OPENAI_API_KEY`
- Azure Speech: `AZURE_SPEECH_KEY`, `AZURE_SPEECH_REGION`
- Google Cloud: `GOOGLE_APPLICATION_CREDENTIALS`

**Large Language Model (LLM):**
- OpenAI GPT: `OPENAI_API_KEY`
- Anthropic Claude: `ANTHROPIC_API_KEY`
- Azure OpenAI: `AZURE_OPENAI_API_KEY`, `AZURE_OPENAI_ENDPOINT`

**Text-to-Speech (TTS):**
- OpenAI TTS: `OPENAI_API_KEY`
- ElevenLabs: `ELEVENLABS_API_KEY`
- Azure Speech: `AZURE_SPEECH_KEY`, `AZURE_SPEECH_REGION`

### Docker Compose Profiles

#### Production Mode (`docker-compose.yml`)
- Optimized for production deployment
- Minimal resource usage
- Health checks enabled
- Automatic restarts

#### Development Mode (`docker-compose.dev.yml`)
- Hot reloading for code changes
- Debug logging enabled
- Development tools included
- Source code mounted as volumes

#### Testing Profile
```bash
# Run tests in container
docker-compose -f docker-compose.dev.yml --profile testing run --rm test-runner
```

## Services

### LiveKit Server
- **Port:** 7880 (WebSocket), 7881 (TCP), 7882 (UDP)
- **Purpose:** Real-time communication server
- **Health Check:** HTTP endpoint on port 7880

### Voice Agent
- **Purpose:** Main application handling voice interactions
- **Dependencies:** LiveKit server, AI services
- **Health Check:** Python import test

### Redis (Optional)
- **Port:** 6379
- **Purpose:** Session persistence (production profile)
- **Usage:** Enable with `--profile production`

## Development Workflow

### Hot Reloading
In development mode, source code changes are automatically reflected:

```bash
# Start development environment
docker-compose -f docker-compose.dev.yml up -d

# Make changes to src/ files
# Container automatically picks up changes
```

### Running Tests
```bash
# Run all tests
docker-compose -f docker-compose.dev.yml --profile testing run --rm test-runner

# Run specific test file
docker-compose -f docker-compose.dev.yml --profile testing run --rm test-runner python -m pytest tests/test_voice_agent.py -v
```

### Debugging
```bash
# View logs
docker-compose logs -f voice-agent

# Access container shell
docker-compose exec voice-agent bash

# View LiveKit server logs
docker-compose logs -f livekit-server
```

## Connecting to the Voice Agent

### Using LiveKit Client SDKs

**JavaScript/Web:**
```javascript
import { Room, RoomEvent } from 'livekit-client';

const room = new Room();
await room.connect('ws://localhost:7880', token);

// Enable microphone
await room.localParticipant.enableCameraAndMicrophone();
```

**Python Client:**
```python
import asyncio
from livekit import rtc

async def main():
    room = rtc.Room()
    await room.connect("ws://localhost:7880", token)
    
    # Enable microphone
    source = rtc.AudioSource(sample_rate=48000, num_channels=1)
    track = rtc.LocalAudioTrack.create_audio_track("microphone", source)
    await room.local_participant.publish_track(track)

asyncio.run(main())
```

### Testing with LiveKit CLI
```bash
# Install LiveKit CLI
npm install -g @livekit/cli

# Generate test token
livekit-cli token create \
  --api-key devkey \
  --api-secret devsecret \
  --room test-room \
  --identity test-user

# Connect to room
livekit-cli join-room \
  --url ws://localhost:7880 \
  --token <generated-token>
```

## Troubleshooting

### Common Issues

**1. Services won't start**
```bash
# Check Docker is running
docker info

# Check logs
docker-compose logs

# Verify environment variables
docker-compose config
```

**2. Voice agent can't connect to AI services**
```bash
# Check API keys in .env file
cat .env

# Test API connectivity
docker-compose exec voice-agent python -c "import openai; print('OpenAI configured')"
```

**3. LiveKit connection issues**
```bash
# Check LiveKit server status
curl http://localhost:7880/

# View LiveKit logs
docker-compose logs livekit-server

# Verify ports are available
netstat -an | grep 7880
```

**4. Permission issues (Linux/macOS)**
```bash
# Fix file permissions
sudo chown -R $USER:$USER .

# Make scripts executable
chmod +x scripts/docker-setup.sh
```

### Health Checks

All services include health checks:

```bash
# Check service health
docker-compose ps

# View health check logs
docker inspect <container_name> | grep -A 10 Health
```

### Resource Usage

Monitor resource usage:

```bash
# View resource usage
docker stats

# View disk usage
docker system df

# Clean up unused resources
docker system prune -f
```

## Production Deployment

### Security Considerations

1. **Use strong API keys** and rotate them regularly
2. **Enable HTTPS** for production LiveKit deployment
3. **Use secrets management** instead of .env files
4. **Limit network access** with firewalls
5. **Enable logging** and monitoring

### Scaling

```bash
# Scale voice agent instances
docker-compose up --scale voice-agent=3

# Use Redis for session persistence
docker-compose --profile production up
```

### Monitoring

```bash
# View logs with timestamps
docker-compose logs -f -t

# Export logs
docker-compose logs > voice-agent.log

# Monitor resource usage
docker stats --format "table {{.Container}}\t{{.CPUPerc}}\t{{.MemUsage}}"
```

## Support

For issues and questions:

1. Check the logs: `docker-compose logs`
2. Verify configuration: `docker-compose config`
3. Test connectivity: `curl http://localhost:7880/`
4. Review environment variables in `.env`

## Cleanup

To completely remove all containers and data:

```bash
# Stop and remove containers
docker-compose down -v

# Remove images
docker rmi $(docker images -q loan-reminder-voice-agent*)

# Clean up system
docker system prune -a -f
```