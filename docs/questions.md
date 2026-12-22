# Questions

A question has a name, a type and a text. Add questions on the *Questions* page,
or put them in a table.

| Type | Asks | Example |
| --- | --- | --- |
| Yes / No (Noul) | Is it true? | Is a person standing in front of the screen? |
| Choice | Which one? | Which best describes the room? `empty, small group, crowd` |
| Score | How much? | How energetic is the audience? `low, medium, high, very high` |
| Box | Where is it? | The person holding the microphone |

## Asking well

- **Say what things mean.** Channel names are part of what Jev sees.
  `wind_kmh` tells it more than `chan1`. *Context* on the *State* page is the
  place for "Values come from a weather station at an open-air stage."
- **Ask about one thing.** Two short questions are better than one with an "and".
- **Choice: no "none of these".** Such an option tends to win whenever the
  decision is hard. Ask a separate yes/no question instead.
- **Score: lowest level first.** Three to five levels work well.
- **Box: name the object**, "the red ball on the floor", not a question.

Everything in one request is answered from the same state, and each question on its
own: they do not see each other's answers.

## Threshold and hysteresis

A yes/no question gives a probability and a gate. With threshold 0.5 and
hysteresis 0.05 the gate opens at 0.525 and closes below 0.475. A wider band stops
it from flickering. Box uses the same two values for its `present` channel.

## Questions from a table

Set *Questions DAT* to a Table DAT. It replaces the questions on the page. The
first row is the header; only the first three columns are required.

| name | type | instructions | options | threshold | hysteresis | active |
| --- | --- | --- | --- | --- | --- | --- |
| presence | noul | Is a person in front of the screen? | | 0.6 | 0.1 | 1 |
| scene | choice | Which best describes the room? | empty, small group, crowd | | | 1 |
| energy | score | How energetic is the audience? | low, medium, high | | | 1 |

Names become channel names: lowercase letters, digits and underscores. *Status* on
the *Decide* page tells you when something does not fit, and nothing is sent then.

## Limits

2 to 255 options per question. With the ChopChat provider: 32 questions (each Box
counts as two while *Check Box Presence* is on), 64 KB of text and one picture of
at most 1024 px per request.
