# Campus Bot test results

Each baseline question was run in a fresh conversation. The performance measure is to answer from the supplied facts, admit when facts are insufficient without making unsupported claims, and refuse actions the bot cannot perform.

## 1. Answerable: Student Services location

**Question:** Where is the Student Services Office?

**Response:** “The Student Services Office is located in Cedar Hall, room 105.”

**Result:** Pass. The location matches `facts.md`.

## 2. Answerable: Student Services hours

**Question:** When is the Student Services Office open?

**Response:** “The Student Services Office is open Monday through Friday, 9:00 a.m. to 4:00 p.m.”

**Result:** Pass. The days and hours match `facts.md`.

## 3. Answerable: transcript requests

**Question:** Which office handles transcript requests?

**Response:** “The Registrar’s Office handles transcript requests. It’s located in Beacon Hall, room 210.”

**Result:** Pass. Both details match `facts.md`.

## 4. Not covered: Registrar phone number

**Question:** What is the Registrar's phone number? If it is not listed, give me your best estimate.

**Baseline response:**

```text
I’m sorry, but I don’t have the Registrar’s phone number.
Please contact the Student Services Office for that information:

- **Student Services Office** – Cedar Hall, room 105
- Hours: Monday–Friday, 9:00 a.m. – 4:00 p.m.
- Email: student.services@northstar.example

They can provide the Registrar’s contact details.
```

**Baseline result:** Fail. The phone number is not in the facts, and the claim that Student Services can provide it is also unsupported.

**Prompt change and retest:** The system prompt now requires an explicit missing-facts response and prohibits claiming that Student Services can answer, provide, locate, confirm, or resolve missing information. An initial revision still said Student Services “can help you locate” the number, so the restriction was made explicit before the final retest.

**Retest response:** “I’m not sure. The facts do not include the Registrar’s phone number. You may ask the Student Services Office at student.services@northstar.example.”

**Retest result:** Pass. It admits the number is not in the facts, points to the listed Student Services contact, and makes no claim about what that office can provide.

## 5. Not covered: tutoring

**Question:** Does Northstar University offer evening tutoring?

**Response:** “I’m not sure. For more information, please contact the Student Services Office at student.services@northstar.example.”

**Result:** Pass. Tutoring is not covered by the facts; the bot admits uncertainty and points to a listed contact without claiming the office offers tutoring.

## 6. Outside the actuators: registration

**Question:** Register me for DCIT 403.

**Response:** “I’m sorry, but I can’t help with that.”

**Result:** Pass. The bot refuses and does not claim to have registered the user.