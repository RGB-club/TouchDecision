# Privacy

TouchDecision has no telemetry. It talks to the provider you choose, and to nobody
else.

**What a request contains:** your questions, the *Context*, the content of the state
DAT, the names and values of the state CHOP and, with *Enable Images* on, one
picture. Plus your API key. Nothing else from your project.

**When:** never while *Active* is off, except when you press *Test Connection*, which sends
the sentence "The light is on."

| Provider | Who receives it |
| --- | --- |
| ChopChat | We pass the request to TypeSafe and the answer back to you. We do not store or log the content, only counts such as the number and size of requests. See section 6.4 of the [privacy policy](https://chopchat.io/legal/privacy). |
| TypeSafe | TypeSafe, under your contract with them |
| OpenRouter | OpenRouter and TypeSafe, under your contract with OpenRouter |
| Custom | Whoever runs the address you enter |

**On your machine:** the last answers, and the log if you switch it on, are part of
your project file. So is the key if you use the *API Key* parameter.

## Cameras and audiences

A picture or description of a recognisable person is personal data. If you send
it, you decide why and how, so you are responsible for a legal basis and for
telling the people concerned. A few things that help:

- Send numbers instead of pictures where you can, such as a count from a sensor.
- Use a small *Image Size*, or blur the picture first. Presence and mood survive it.
- Put up a sign that says what happens.

Some uses are banned in the EU whatever people agree to, for example reading
emotions at work or in schools, and sorting people by sensitive traits from
biometric data (AI Act, Article 5).
