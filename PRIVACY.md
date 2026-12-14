# Privacy: Helmcode model provider plugin for Dify

This plugin connects a Dify workspace to the Helmcode API. It is published by Helmcode S.L. (NIF B44788511, Avenida Quinto Centenario, 27, 38683 Santiago del Teide, Santa Cruz de Tenerife, Spain). Privacy contact: info@helmcode.com.

## What the plugin does with your data

The plugin stores nothing, collects no telemetry and has no analytics. It makes requests to one host only: `api.helmcode.com`, or the API Base URL you set yourself for a dedicated or on-premise Helmcode deployment.

## What is sent to Helmcode

| When | Endpoint | Data sent |
|---|---|---|
| You save the API key | `GET /v1/models` | Your API key, in the `Authorization` header |
| A language model runs | `POST /v1/chat/completions` | The messages of the conversation (text, and images if you attach them), tool definitions and tool results, and the model parameters |
| A knowledge base is indexed or queried | `POST /v1/embeddings` | The text chunks or the query |
| Retrieved passages are reranked | `POST /v1/rerank` | The query and the candidate passages |
| Audio is transcribed | `POST /v1/audio/transcriptions` | The audio file |
| Text is read aloud | `POST /v1/audio/speech` | The text and the chosen voice |

Every request carries your Helmcode API key. Dify's end-user identifier is **not** forwarded: the plugin leaves the `user` field out of every request.

## What Helmcode does with it

- **Zero logs of content.** Prompts, completions, documents and audio are processed in memory to answer the request and are not stored.
- **No training.** Nothing you send is used to train or fine-tune a model.
- **Where it runs.** The models in this plugin run on servers Helmcode operates in Germany and Finland.
- **What is kept.** API key metadata and aggregate request and token counts, for billing.
- **Network edge.** Requests to `api.helmcode.com` enter through Cloudflare, which terminates TLS and passes the request on without storing its content. Cloudflare is listed as a sub-processor.

The terms that bind Helmcode are the ones in your contract and data processing agreement, which list every sub-processor. The public summary is at <https://helmcode.com/security>, and the website privacy policy at <https://helmcode.com/privacy>.

## Your Dify installation

Dify itself stores your conversations, knowledge bases and logs according to its own configuration and privacy policy. This plugin does not change that.
