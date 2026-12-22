# Providers

| Provider | Key | Cost | Models |
| --- | --- | --- | --- |
| ChopChat | [chopchat.io dashboard](https://chopchat.io/dashboard/ide), free account | free daily allowance, currently 500 requests | Jev 1.16, 1.14, 1.13 |
| TypeSafe | [typesafe.ai](https://typesafe.ai) | see TypeSafe's price list; $0.042 per million input tokens when this was written, answers free | Jev 1.16, 1.14, 1.13 |
| OpenRouter | [openrouter.ai](https://openrouter.ai) | see OpenRouter | Jev 1.14, 1.13 |
| Custom | yours | yours | yours |

**ChopChat** passes your request on to TypeSafe with our key. The allowance is per
account, resets at midnight UTC, and can change. Pictures go at 1024 px at most. The `quota` channel shows what is left. The
fastest rate is one request every 2 seconds, so for *Continuous* over a whole day use your
own TypeSafe key.

**OpenRouter** is built to its documentation but not tested with a live account yet.
Tell us how it goes.

**Box** needs Jev 1.14 or newer.

## Where to keep the key

| Key Source | |
| --- | --- |
| Environment Variable | Best for a machine that runs many projects. Windows: search for "environment variables", add a user variable, restart TouchDesigner. The names are `CHOPCHAT_API_KEY`, `TYPESAFE_API_KEY`, `OPENROUTER_API_KEY` and, for Custom, `TOUCHDECISION_KEY`. |
| Key File | A text file with the key in its first line. Keep it outside the project folder. |
| Parameter | The quickest. The key is saved in your `.toe`: remove it before you share the project. |

## Your own server

*Custom* works with any server that speaks TypeSafe's API: the address plus
`/v1/systemone`. `http://` is only accepted for your own machine or network.

For a [self-hosted ChopChat](https://github.com/RGB-club/chopchat-self) that has a
`TYPESAFE_API_KEY` and `DECIDE_ENABLED=1`, enter the full address, for example
`http://localhost:8001/v1/decide`.
