# Changelog

## 0.1.6

- When today's free decisions are used up, the component shows a warning until they reset; before, only *Status* and the `quota` channel said so

## 0.1.5

- An *about* DAT inside the component says what it is, how to write questions and what comes out, for people and AI agents that look inside

## 0.1.4

- A component that is switched on when the project opens keeps showing a missing or refused key; before, *Status* went back to "Ready" while nothing was asked
- Requests no longer cost a late frame each: the certificates are read once, not every time

## 0.1.3

- The help text of *Minimum Interval* no longer mentions the 2 second wait

## 0.1.2

- The ChopChat provider no longer waits 2 seconds between requests; *Minimum Interval* alone sets the pace
- The node shows its channels, so you see the answers without wiring it first

## 0.1.1

- With the ChopChat provider, pictures are sent at 1024 px at most, the largest the free allowance takes

## 0.1.0

First release.

- Yes/no, choice, score and box questions, several per request
- Answers as CHOP channels, a table and Python callbacks
- Triggers: pulse, on change, interval, continuous
- Providers: ChopChat (free daily allowance), TypeSafe, OpenRouter, custom
- Examples: weather and webcam
