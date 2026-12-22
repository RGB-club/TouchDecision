# Parameters

Hover over a parameter in TouchDesigner for the same text in short.

## Decide

| Parameter | Default | |
| --- | --- | --- |
| Active | off | Nothing is sent while this is off, except by *Test Connection*. |
| Decide | | Ask now, or as soon as *Minimum Interval* allows. |
| Status | | What happened last. |
| Mode | Pulse | **Pulse**: only when asked. **On Change**: when the state changes. **Interval**: every *Interval* seconds. **Continuous**: again as soon as the answer is there. |
| Interval | 5 | Seconds, for *Interval* mode. |
| Minimum Interval | 0.5 | Never ask more often than this, in any mode. At least 2 seconds with ChopChat. |
| Change Threshold | 0.01 | *On Change*: how far a channel has to move. |
| Image Change | 0.03 | *On Change*: average brightness difference that counts as a new picture. |
| Callbacks DAT | | See [Callbacks](outputs.md#callbacks). |

## Questions

See [Questions](questions.md). *+* adds one.

## State

| Parameter | Default | |
| --- | --- | --- |
| Context | | Fixed text sent with every request. |
| State DAT | | Text, or a table. Two columns are read as names and values. |
| State CHOP | | The first sample of every channel, with its name. |
| Decimal Places | 3 | Channel values are rounded to this. |

A wired input wins over the parameter: input 1 is the DAT, input 2 the CHOP, input
3 the picture.

## Provider

| Parameter | Default | |
| --- | --- | --- |
| Provider | ChopChat | See [Providers](providers.md). |
| Model | jev-1.16.0 | Always a fixed version, so answers do not change under a running show. |
| Base URL | | *Custom* only. |
| Key Source, Key Variable, Key File, API Key | Environment Variable | See [Where to keep the key](providers.md#where-to-keep-the-key). |
| Test Connection | | Sends one tiny question. |
| Get a ChopChat Key | | Opens your dashboard in the browser. |

## Danger Zone

TypeSafe calls picture input and Box experimental: answers and limits can change
between versions. Test before a show.

| Parameter | Default | |
| --- | --- | --- |
| Enable Images | off | Sends one picture with every request and allows Box questions. |
| Image TOP | | Used when input 3 is not wired. |
| Image Size | 512 | Longest side in pixels, 280 to 1568, with the ChopChat provider at most 1024. The aspect stays; a side under 280 is padded with black. |
| Image Format, JPEG Quality | JPEG, 80 | PNG is larger and exact. |
| Check Box Presence | on | Asks a hidden yes/no question with every Box. |

Reading the picture back from the GPU takes a moment on the main thread. Keep
*Image Size* small if you see a hitch.

## Debug

| Parameter | Default | |
| --- | --- | --- |
| Cache | on | The same state and questions are not sent twice. Keeps 128 answers until the project closes. |
| Timeout | 10 | Seconds to wait for an answer. |
| Log Requests | off | Writes requests and responses to output 3, without keys and picture data. The log is saved with your project. |
| Log Length | 100 | Rows to keep. |
| Version | | |
