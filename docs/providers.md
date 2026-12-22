# Providers

| Provider | Key | Cost | Models |
| --- | --- | --- | --- |
| ChopChat | [chopchat.io dashboard](https://chopchat.io/dashboard/ide), free account | free daily allowance, currently 250 requests; more with a subscription | Jev 1.16, 1.14, 1.13 |
| TypeSafe | [typesafe.ai](https://typesafe.ai) | see TypeSafe's price list; $0.042 per million input tokens when this was written, answers free | Jev 1.16, 1.14, 1.13 |
| OpenRouter | [openrouter.ai](https://openrouter.ai) | see OpenRouter | Jev 1.14, 1.13 |
| Custom | yours | yours | yours |

**ChopChat** passes your request on to TypeSafe with our key. The allowance is per
account, resets at midnight UTC, and can change. Pictures go at 1024 px at most. The `quota` channel shows what is left.

| | Per day | Enough for |
| --- | --- | --- |
| Free account | 250 requests | 250 requests, fewer if they carry very long texts (at most 1 million tokens) |
| Subscriber | 2 million tokens | about 6,500 short text requests, 2,600 pictures at 512 x 288 or 1,000 at 1024 x 576 |

A short text request every 15 seconds can run all day with a subscription. For *Continuous*
use your own TypeSafe key: at one request every 0.5 seconds, 250 last about two minutes
and a subscriber's allowance less than an hour.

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
