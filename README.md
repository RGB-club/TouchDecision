# TouchDecision

Ask an AI typed questions about your running TouchDesigner project and get the
answers back as CHOP channels.

![A question is typed into the TouchDecision parameters, then its channels show the answer while the picture changes](docs/touchdecision.gif)

*Is someone in front of the screen? Which of these four scenes fits? How
energetic is the room, from low to very high? Where in the picture is the
microphone?* One `.tox`, no scripting, nothing to install.

- **Answers are numbers.** Probabilities, an option index, a level, a box in UV
  coordinates. Wire them into a Switch, Logic, Lag or Filter CHOP.
- **Several questions, one request.** They are answered together, usually in
  under half a second.
- **Your frames keep running.** Requests happen on a background thread.
- **Several ways in.** A free daily allowance with a
  [ChopChat](https://chopchat.io) key, or your own TypeSafe or OpenRouter account.

The answers come from [Jev](https://typesafe.ai), a decision model by TypeSafe.
It does not write text: it picks, rates and locates. It is made for decisions
every few seconds, not for tracking every frame.

## Install

1. Download `TouchDecision.tox` from the
   [latest release](https://github.com/RGB-club/touchdecision/releases/latest).
2. Drag it into your network.

Built and tested with TouchDesigner 2025.33550 on Windows. Nothing in it is
Windows-only, but macOS is not tested yet. The free Non-Commercial license is enough.

## Your first question

1. **Key.** On the *Provider* page press **Get a ChopChat Key** and create an API
   key in your dashboard (a free account is enough). Set it as the environment
   variable `CHOPCHAT_API_KEY` and restart TouchDesigner, or see
   [other ways to store a key](docs/providers.md#where-to-keep-the-key).
   Press **Test Connection**: *Status* on the *Decide* page says "Connected".
2. **Question.** On the *Questions* page enter the name `calm` and the question
   `Is the sea calm?`
3. **State.** This is what Jev gets to see. Wire a Constant CHOP with a channel
   `wave_height_m` into the second input.
4. **Ask.** On the *Decide* page switch **Active** on and press **Decide**.

The first output now has `calm_p_yes`, the probability from 0 to 1, and
`calm_gate`, which is 1 when the probability is above your threshold. Set *Mode*
to *On Change* and it asks again whenever the wave height moves.

Two ready-made setups are in [examples](examples): `weather.tox` (numbers in, a
scene out) and `webcam.tox` (is someone there, and where).

## Documentation

- [Questions](docs/questions.md): the four types and how to ask well
- [Outputs](docs/outputs.md): every channel, the tables, Python callbacks
- [Parameters](docs/parameters.md): every parameter, page by page
- [Providers](docs/providers.md): keys, models, costs, self-hosting
- [Privacy](docs/privacy.md): what is sent, and to whom

## Good to know

- The component ships switched off. Nothing is sent until you switch *Active* on
  or press *Test Connection*.
- Jev can be wrong. Do not let it decide anything that could hurt someone or that
  has legal or similar consequences for a person.
- Pictures of people are personal data. See [Privacy](docs/privacy.md) before you
  point a camera at an audience.

## Build and contribute

The component is built from the files in `src/`. [AGENTS.md](AGENTS.md) explains the
structure, the build and the tests. Bug reports and pull requests are welcome.

## Made with

TouchDecision was built with [ChopChat](https://chopchat.io), the TouchDesigner
assistant, and [Claude Code](https://claude.com/claude-code).

## License

[MIT](LICENSE), © RGB Club FlexCo. TouchDecision is an independent project, not
affiliated with Derivative or TypeSafe. Each provider has its own terms.
