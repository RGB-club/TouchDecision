# TouchDecision

Asks a decision model (Jev, by TypeSafe) typed questions about what is going on in
this project and returns the answers as CHOP channels, about 0.3 s per request. For
decisions a threshold or a sensor cannot make: judging a picture or a text, moods,
categories. Free and open source (MIT). Nothing in here needs editing: everything
is set with the parameters and inputs of the component.

Docs: https://github.com/RGB-club/touchdecision (README and docs folder)

## Set up

1. Write the questions (below).
2. Wire what they are about: input 1 text or a table (DAT), input 2 channels (CHOP),
   input 3 a picture (TOP, also needs Enableimages on). Or set Statedat, Statechop,
   Imagetop. Context is fixed text sent along. The model sees channel and column
   names, so name them clearly: wind_kmh, not chan1.
3. API key: the user enters it. Keysource says where it is: env (variable named in
   Keyenv), file (Keyfile) or par (Apikey, saved in the .toe). A key for Provider
   chopchat comes from the user's chopchat.io dashboard, with free requests every day.
4. Turn Active on. Mode: pulse (only when Decide is pulsed), change, interval,
   continuous. Every request counts against the allowance or costs money.

Status says what happened last, or what is wrong.

## Questions

Either the sequence Q on the Questions page (Q0name, Q0type, Q0instructions,
Q0options, Q0threshold, Q0hysteresis, Q0active, then Q1name ...; add blocks with
seq.Q.numBlocks), or a Table DAT in Questionsdat, which replaces them. Its first row
is the header; name, type and instructions are required:

name      type    instructions                        options                    threshold  hysteresis  active
presence  noul    Is a person in front of the screen?                            0.6        0.1         1
scene     choice  Which best describes the room?      empty, small group, crowd                         1
energy    score   How energetic is the audience?      low, medium, high                                 1
mic       box     The person holding the microphone                                                     1

- noul: yes or no. The gate opens at threshold + hysteresis / 2 and closes below
  threshold - hysteresis / 2.
- choice: one of the options. No "none of these" option: ask a separate noul.
- score: options are the levels, lowest first.
- box: where something is in the picture. Name the object, do not ask. Needs
  Enableimages and a picture.

## Outputs

Output 1, CHOP, one sample per channel. Channels exist before the first answer:

- noul: <name>_p_yes (0 to 1), <name>_gate (0 or 1)
- choice: <name>_index (from 0), <name>_confidence, <name>_p_<option>
- score: <name>_value (0 to 1), <name>_level (from 0), <name>_confidence, <name>_p_<level>
- box: <name>_x0 _y0 _x1 _y1 _cx _cy _w _h (0 to 1, origin bottom left), _confidence,
  <name>_present (0 or 1)
- all: <name>_changed, 1 for one frame when the answer changed
- status: busy, stale, latency, cost, cost_total, quota, error, requests

Output 2, DAT: one readable row per question. Output 3, DAT: log, when Logrequests is on.

Python: op('touchDecision').Decide() asks now, op('touchDecision').Channels() returns
all channels as a dictionary. Pulse Createcallbacks for onDecision, onGateChange, onError.
