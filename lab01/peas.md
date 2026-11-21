# Campus Bot PEAS

| Component | Description |
| --- | --- |
| Performance | Gives accurate, concise answers using only the supplied facts; says when the facts are insufficient and points the user to Student Services without claiming it can resolve the question; does not pretend to perform actions. |
| Environment | The fictional Northstar University campus information represented in `facts.md`, along with the user and the ongoing text conversation. |
| Actuators | Text replies in the terminal only. The bot cannot register students, book appointments, or make or change records. |
| Sensors | User messages entered in the terminal, plus the conversation history retained by the program. |

The system prompt turns the performance measure into rules, loads the environment facts from `facts.md`, and states the actuator limits.

## Environment classification

| Property | Classification | Justification |
| --- | --- | --- |
| Observability | Partially observable | The bot sees the conversation and the supplied facts, but has no access to live campus conditions or other information omitted from the facts. |
| Determinism | Stochastic | The language model can produce different text for the same question, even though the supplied facts remain the same. |
| Episodic or sequential | Sequential | The bot retains conversation history, so a later question or answer can depend on earlier turns. |
| Static or dynamic | Dynamic | The user can add new messages between turns, changing the conversational context the bot must answer. |
| Discrete or continuous | Discrete | The bot receives and sends text in distinct turns and reasons over named offices, rooms, and schedules. |
| Agents | Multi-agent | The interaction includes the bot and a user who supplies questions and may respond to the bot. |