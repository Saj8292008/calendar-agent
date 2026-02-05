# Calendar Agent

An AI-powered calendar management system with Apple Calendar integration, smart conflict detection, and automated reminders.

## Features

- **Natural Language Scheduling**: Talk to the agent naturally to schedule events
- **Apple Calendar Integration**: Syncs with your iCloud calendar via CalDAV
- **Smart Conflict Detection**: Automatically detects scheduling conflicts and suggests alternatives
- **Automated Reminders**: Get notifications before your events
- **Conversational Interface**: Chat-based interaction powered by Claude

## Setup

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure Apple Calendar

To connect to Apple Calendar, you need to:

1. Generate an app-specific password for iCloud:
   - Go to https://appleid.apple.com
   - Sign in with your Apple ID
   - In the Security section, click "Generate Password" under App-Specific Passwords
   - Copy the generated password

2. Copy `.env.example` to `.env`:
   ```bash
   cp .env.example .env
   ```

3. Edit `.env` and add your credentials:
   ```
   ANTHROPIC_API_KEY=your_claude_api_key
   CALDAV_URL=https://caldav.icloud.com
   CALDAV_USERNAME=your_apple_id@icloud.com
   CALDAV_PASSWORD=your_app_specific_password
   ```

### 3. Get Claude API Key

1. Sign up at https://console.anthropic.com
2. Create an API key
3. Add it to your `.env` file

## Usage

Run the calendar agent:

```bash
python calendar_agent.py
```

### Example Conversations

**Scheduling an event:**
```
You: Schedule a meeting with Sarah tomorrow at 2pm for 1 hour
Agent: I'll schedule that for you...
```

**Checking your schedule:**
```
You: What do I have tomorrow?
Agent: Here are your events for tomorrow:
- Team Meeting: 10:00 AM to 11:00 AM
- Lunch with Sarah: 2:00 PM to 3:00 PM
```

**Conflict detection:**
```
You: Schedule a dentist appointment tomorrow at 2:30pm
Agent: Warning: This conflicts with "Lunch with Sarah" (2:00 PM - 3:00 PM)
Alternative time slots:
1. 11:00 AM - 12:00 PM
2. 3:30 PM - 4:30 PM
```

## How It Works

### Components

1. **CalendarAgent**: Main conversational interface using Claude
2. **AppleCalendarClient**: Handles CalDAV connection to iCloud
3. **ConflictDetector**: Analyzes events for time conflicts
4. **ReminderSystem**: Background service for event notifications

### Architecture

```
┌─────────────────┐
│  User Input     │
└────────┬────────┘
         │
         ▼
┌─────────────────┐      ┌──────────────────┐
│ CalendarAgent   │◄────►│  Claude API      │
│ (AI Interface)  │      └──────────────────┘
└────────┬────────┘
         │
         ├──────────────────┐
         │                  │
         ▼                  ▼
┌─────────────────┐  ┌──────────────────┐
│ ConflictDetector│  │ ReminderSystem   │
└────────┬────────┘  └──────────────────┘
         │
         ▼
┌─────────────────┐
│Apple Calendar   │
│  (via CalDAV)   │
└─────────────────┘
```

## Configuration

Edit `.env` to customize:

- `REMINDER_LEAD_TIME_MINUTES`: How many minutes before an event to send reminders (default: 15)

## Troubleshooting

**Can't connect to Apple Calendar?**
- Verify your app-specific password is correct
- Make sure you're using your full Apple ID email
- Check that iCloud Calendar is enabled on your account

**No reminders appearing?**
- The reminder system checks every minute
- Make sure you have events scheduled within the lead time window

## License

MIT
