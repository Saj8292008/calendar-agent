"""
Calendar Agent - AI-powered calendar management with Apple Calendar integration
"""

import os
import caldav
from datetime import datetime, timedelta
from typing import List, Dict, Optional
import anthropic
from dotenv import load_dotenv
import pytz
from icalendar import Calendar, Event as ICalEvent
import schedule
import time
import threading

# Load environment variables
load_dotenv()


class CalendarEvent:
    """Represents a calendar event"""
    def __init__(self, summary: str, start: datetime, end: datetime,
                 description: str = "", location: str = ""):
        self.summary = summary
        self.start = start
        self.end = end
        self.description = description
        self.location = location

    def __repr__(self):
        return f"Event({self.summary}, {self.start} - {self.end})"

    def to_dict(self):
        return {
            "summary": self.summary,
            "start": self.start.isoformat(),
            "end": self.end.isoformat(),
            "description": self.description,
            "location": self.location
        }


class AppleCalendarClient:
    """Handles Apple Calendar integration via CalDAV"""

    def __init__(self):
        self.url = os.getenv('CALDAV_URL')
        self.username = os.getenv('CALDAV_USERNAME')
        self.password = os.getenv('CALDAV_PASSWORD')
        self.client = None
        self.calendar = None

    def connect(self):
        """Connect to Apple Calendar via CalDAV"""
        try:
            self.client = caldav.DAVClient(
                url=self.url,
                username=self.username,
                password=self.password
            )
            principal = self.client.principal()
            calendars = principal.calendars()

            if calendars:
                # Use the first available calendar
                self.calendar = calendars[0]
                print(f"Connected to calendar: {self.calendar.name}")
                return True
            else:
                print("No calendars found")
                return False
        except Exception as e:
            print(f"Failed to connect to Apple Calendar: {e}")
            return False

    def get_events(self, start_date: datetime, end_date: datetime) -> List[CalendarEvent]:
        """Retrieve events within a date range"""
        if not self.calendar:
            return []

        try:
            events = self.calendar.date_search(start=start_date, end=end_date)
            calendar_events = []

            for event in events:
                ical = Calendar.from_ical(event.data)
                for component in ical.walk():
                    if component.name == "VEVENT":
                        summary = str(component.get('summary', 'No Title'))
                        start = component.get('dtstart').dt
                        end = component.get('dtend').dt
                        description = str(component.get('description', ''))
                        location = str(component.get('location', ''))

                        # Convert to datetime if date only
                        if isinstance(start, datetime):
                            start_dt = start
                        else:
                            start_dt = datetime.combine(start, datetime.min.time())

                        if isinstance(end, datetime):
                            end_dt = end
                        else:
                            end_dt = datetime.combine(end, datetime.min.time())

                        calendar_events.append(CalendarEvent(
                            summary=summary,
                            start=start_dt,
                            end=end_dt,
                            description=description,
                            location=location
                        ))

            return calendar_events
        except Exception as e:
            print(f"Error fetching events: {e}")
            return []

    def create_event(self, event: CalendarEvent) -> bool:
        """Create a new calendar event"""
        if not self.calendar:
            return False

        try:
            cal = Calendar()
            cal.add('prodid', '-//Calendar Agent//EN')
            cal.add('version', '2.0')

            ical_event = ICalEvent()
            ical_event.add('summary', event.summary)
            ical_event.add('dtstart', event.start)
            ical_event.add('dtend', event.end)
            if event.description:
                ical_event.add('description', event.description)
            if event.location:
                ical_event.add('location', event.location)

            cal.add_component(ical_event)

            self.calendar.save_event(cal.to_ical())
            print(f"Event created: {event.summary}")
            return True
        except Exception as e:
            print(f"Error creating event: {e}")
            return False


class ConflictDetector:
    """Detects and resolves scheduling conflicts"""

    @staticmethod
    def check_conflicts(new_event: CalendarEvent, existing_events: List[CalendarEvent]) -> List[CalendarEvent]:
        """Check if new event conflicts with existing events"""
        conflicts = []

        for event in existing_events:
            # Check for time overlap
            if (new_event.start < event.end and new_event.end > event.start):
                conflicts.append(event)

        return conflicts

    @staticmethod
    def suggest_alternatives(new_event: CalendarEvent, conflicts: List[CalendarEvent],
                           existing_events: List[CalendarEvent]) -> List[Dict]:
        """Suggest alternative time slots"""
        suggestions = []
        duration = new_event.end - new_event.start

        # Try slots before and after the original time
        search_start = new_event.start - timedelta(hours=2)
        search_end = new_event.end + timedelta(hours=4)

        current_slot = search_start
        while current_slot < search_end:
            test_event = CalendarEvent(
                summary=new_event.summary,
                start=current_slot,
                end=current_slot + duration,
                description=new_event.description,
                location=new_event.location
            )

            if not ConflictDetector.check_conflicts(test_event, existing_events):
                suggestions.append({
                    "start": current_slot,
                    "end": current_slot + duration,
                    "reason": "No conflicts"
                })

                if len(suggestions) >= 3:
                    break

            current_slot += timedelta(minutes=30)

        return suggestions


class ReminderSystem:
    """Handles automated reminders for events"""

    def __init__(self, calendar_client: AppleCalendarClient):
        self.calendar_client = calendar_client
        self.lead_time = int(os.getenv('REMINDER_LEAD_TIME_MINUTES', 15))
        self.running = False
        self.thread = None

    def check_upcoming_events(self):
        """Check for upcoming events and send reminders"""
        now = datetime.now()
        check_until = now + timedelta(minutes=self.lead_time + 5)

        events = self.calendar_client.get_events(now, check_until)

        for event in events:
            time_until = (event.start - now).total_seconds() / 60

            if 0 < time_until <= self.lead_time:
                self.send_reminder(event, time_until)

    def send_reminder(self, event: CalendarEvent, minutes_until: float):
        """Send reminder notification"""
        print(f"\n{'='*60}")
        print(f"REMINDER: Upcoming Event!")
        print(f"Event: {event.summary}")
        print(f"Time: {event.start.strftime('%I:%M %p')}")
        print(f"In: {int(minutes_until)} minutes")
        if event.location:
            print(f"Location: {event.location}")
        print(f"{'='*60}\n")

    def start(self):
        """Start the reminder system"""
        def run_scheduler():
            schedule.every(1).minutes.do(self.check_upcoming_events)
            while self.running:
                schedule.run_pending()
                time.sleep(1)

        self.running = True
        self.thread = threading.Thread(target=run_scheduler, daemon=True)
        self.thread.start()
        print("Reminder system started")

    def stop(self):
        """Stop the reminder system"""
        self.running = False
        if self.thread:
            self.thread.join()
        print("Reminder system stopped")


class CalendarAgent:
    """AI-powered conversational calendar agent"""

    def __init__(self):
        self.api_key = os.getenv('ANTHROPIC_API_KEY')
        self.client = anthropic.Anthropic(api_key=self.api_key)
        self.calendar_client = AppleCalendarClient()
        self.conflict_detector = ConflictDetector()
        self.reminder_system = None
        self.conversation_history = []

    def start(self):
        """Initialize the agent"""
        print("Starting Calendar Agent...")

        if not self.calendar_client.connect():
            print("Warning: Could not connect to Apple Calendar. Using offline mode.")

        self.reminder_system = ReminderSystem(self.calendar_client)
        self.reminder_system.start()

        print("\nCalendar Agent ready! I can help you:")
        print("- Schedule events")
        print("- Check your calendar")
        print("- Detect conflicts")
        print("- Get reminders")
        print("\nType 'quit' to exit\n")

    def get_calendar_context(self, days_ahead: int = 7) -> str:
        """Get current calendar state for context"""
        now = datetime.now()
        future = now + timedelta(days=days_ahead)
        events = self.calendar_client.get_events(now, future)

        if not events:
            return "No upcoming events in the next 7 days."

        context = f"Upcoming events (next {days_ahead} days):\n"
        for event in sorted(events, key=lambda e: e.start):
            context += f"- {event.summary}: {event.start.strftime('%Y-%m-%d %I:%M %p')} to {event.end.strftime('%I:%M %p')}\n"

        return context

    def process_message(self, user_message: str) -> str:
        """Process user message and generate response"""
        calendar_context = self.get_calendar_context()

        system_prompt = f"""You are a helpful calendar assistant. You help users manage their schedule.

Current calendar state:
{calendar_context}

Current time: {datetime.now().strftime('%Y-%m-%d %I:%M %p')}

When the user wants to schedule an event, respond with a structured format:
ACTION: CREATE_EVENT
SUMMARY: [event name]
START: [ISO format datetime]
END: [ISO format datetime]
DESCRIPTION: [optional description]
LOCATION: [optional location]

When the user wants to check their schedule, respond naturally with the information.
When asked about conflicts, analyze the times and inform the user.
Be conversational and helpful."""

        self.conversation_history.append({
            "role": "user",
            "content": user_message
        })

        response = self.client.messages.create(
            model="claude-sonnet-4-5-20250929",
            max_tokens=1024,
            system=system_prompt,
            messages=self.conversation_history
        )

        assistant_message = response.content[0].text
        self.conversation_history.append({
            "role": "assistant",
            "content": assistant_message
        })

        # Parse for actions
        if "ACTION: CREATE_EVENT" in assistant_message:
            self.handle_create_event(assistant_message)

        return assistant_message

    def handle_create_event(self, response: str):
        """Parse and create event from AI response"""
        try:
            lines = response.split('\n')
            event_data = {}

            for line in lines:
                if line.startswith('SUMMARY:'):
                    event_data['summary'] = line.replace('SUMMARY:', '').strip()
                elif line.startswith('START:'):
                    event_data['start'] = datetime.fromisoformat(line.replace('START:', '').strip())
                elif line.startswith('END:'):
                    event_data['end'] = datetime.fromisoformat(line.replace('END:', '').strip())
                elif line.startswith('DESCRIPTION:'):
                    event_data['description'] = line.replace('DESCRIPTION:', '').strip()
                elif line.startswith('LOCATION:'):
                    event_data['location'] = line.replace('LOCATION:', '').strip()

            if 'summary' in event_data and 'start' in event_data and 'end' in event_data:
                new_event = CalendarEvent(
                    summary=event_data['summary'],
                    start=event_data['start'],
                    end=event_data['end'],
                    description=event_data.get('description', ''),
                    location=event_data.get('location', '')
                )

                # Check for conflicts
                existing_events = self.calendar_client.get_events(
                    new_event.start - timedelta(days=1),
                    new_event.end + timedelta(days=1)
                )

                conflicts = self.conflict_detector.check_conflicts(new_event, existing_events)

                if conflicts:
                    print(f"\nWarning: Event conflicts with {len(conflicts)} existing event(s):")
                    for conflict in conflicts:
                        print(f"  - {conflict.summary} ({conflict.start.strftime('%I:%M %p')} - {conflict.end.strftime('%I:%M %p')})")

                    suggestions = self.conflict_detector.suggest_alternatives(new_event, conflicts, existing_events)
                    if suggestions:
                        print("\nAlternative time slots:")
                        for i, suggestion in enumerate(suggestions, 1):
                            print(f"  {i}. {suggestion['start'].strftime('%I:%M %p')} - {suggestion['end'].strftime('%I:%M %p')}")

                # Create the event
                if self.calendar_client.create_event(new_event):
                    print(f"\nEvent created successfully: {new_event.summary}")

        except Exception as e:
            print(f"Error creating event: {e}")

    def chat(self):
        """Main chat loop"""
        while True:
            try:
                user_input = input("\nYou: ").strip()

                if user_input.lower() in ['quit', 'exit', 'q']:
                    print("Goodbye!")
                    break

                if not user_input:
                    continue

                response = self.process_message(user_input)
                print(f"\nAgent: {response}")

            except KeyboardInterrupt:
                print("\nGoodbye!")
                break
            except Exception as e:
                print(f"Error: {e}")

        if self.reminder_system:
            self.reminder_system.stop()


def main():
    agent = CalendarAgent()
    agent.start()
    agent.chat()


if __name__ == "__main__":
    main()
