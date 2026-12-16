"""What the assistant can do, as switches. Each feature owns tools; a feature that is off takes its tools out of what the model is offered,
and a call to one anyway (written out, or from the checks) is refused in daemon._act. All are on unless settings.json says otherwise."""

# id, group, label, tools. The panel shows them in this order, under their group.
FEATURES = (
    ("screen", "screen", "See the screen", ("see_screen", "save_screenshot")),
    ("windows", "screen", "Windows and apps", ("list_windows", "switch_workspace", "open_apps")),
    ("lock", "screen", "Lock the screen", ("lock_screen",)),
    ("controls", "computer", "Volume, Wi-Fi and more", ("adjust", "change_setting", "notifications")),
    ("status", "computer", "Computer health", ("computer_status",)),
    ("clipboard", "computer", "Clipboard", ("read_clipboard",)),
    ("files", "computer", "Files", ("find_file", "read_file", "open_file")),
    ("music", "everyday", "Music", ("play_song", "media_control")),
    ("weather", "everyday", "Weather", ("weather",)),
    ("time", "everyday", "Time and dates", ("time_and_date",)),
    ("calculate", "everyday", "Sums and conversions", ("calculate",)),
    ("web_search", "everyday", "Web search", ("web_search",)),
    ("reminders", "everyday", "Reminders", ("set_reminder", "list_reminders", "cancel_reminder")),
    ("notes", "everyday", "Notes and to-dos", ("find_note", "save_note", "list_todos", "add_todo", "edit_todo", "reschedule_todo", "complete_todo")),
    ("calendar", "accounts", "Google Calendar", ("calendar_events",)),
    ("gmail", "accounts", "Gmail", ("read_email",)),
    ("memory", "you", "Memory of what you said", ("remember", "recall", "what_i_did")),
    ("agents", "agents", "Coding agents", ("agent_status", "read_agent")),
    ("research", "agents", "Background research", ("ask_agent",)),
    ("usage", "agents", "AI usage and cost", ("usage_report",)),
)
GROUPS = ("screen", "computer", "everyday", "accounts", "you", "agents")
IDS = tuple(f[0] for f in FEATURES)
OWNER = {t: f[0] for f in FEATURES for t in f[3]}
LABEL = {f[0]: f[2] for f in FEATURES}


def clean(value):
    """{id: bool} from whatever is in the file; anything else is dropped, so it keeps its default (on)."""
    return {k: v for k, v in value.items() if k in IDS and isinstance(v, bool)} if isinstance(value, dict) else {}


def on(feature, chosen):
    return chosen.get(feature, True)


def allowed(tool, chosen):
    """A tool no feature owns is never offered; tests check every tool has one."""
    return tool in OWNER and on(OWNER[tool], chosen)


def schemas(all_schemas, chosen):
    return [s for s in all_schemas if allowed(s["function"]["name"], chosen)]


def why_off(tool):
    return f"{LABEL.get(OWNER.get(tool), 'That')} is switched off in the assistant's settings."
