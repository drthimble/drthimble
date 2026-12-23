# Demo for the screenshots

The pictures in the READMEs come from a demo instance of Spine and Thalamus: invented chats, a
demo user `demo`, nothing of a real person. `demo.sh` builds it, starts it, takes the pictures
and removes it again, so they can be made anew after every release.

What it needs:

- checkouts of Spine and Thalamus (next to this repository, or `SPINE` and `THALAMUS`), each
  with `uv sync` done;
- a Hindsight server and an OpenAI-compatible LLM (here llama.cpp, model `LocalLLaMAcpp`), as
  `HINDSIGHT_UPSTREAM` and `LLM_UPSTREAM` (`host:port`). `forward.py` puts each on
  `127.0.0.1`, so the pictures show no address of a network;
- their keys in `$DEMO_DIR/secrets/hindsight-token` and `$DEMO_DIR/secrets/llm-api-key`
  (`DEMO_DIR` is `/Users/Shared/drthimble-demo` unless set);
- Google Chrome, which takes the pictures headless, light, at twice the size;
- ffmpeg, for the GIF.

```bash
export HINDSIGHT_UPSTREAM=host:port LLM_UPSTREAM=host:port
demo/demo.sh setup      # chats, wiki, enrichment, banks demo and demo_summaries, demo user
demo/demo.sh start
demo/demo.sh capture    # $DEMO_DIR/shots/*.png, 1280 x 800 (WIDTH, HEIGHT)
demo/demo.sh record     # $DEMO_DIR/shots/spine-tour.gif, about 25 seconds
demo/demo.sh clean      # stops everything and deletes $DEMO_DIR
```

`capture` cuts the white below the content (`crop.py`). The READMEs show
`spine-tour.gif` (Spine's `docs/images/`) and `thalamus-overview.png` (Thalamus'
`docs/images/`): copy them there and commit them in each repository.

The banks `demo` and `demo_summaries` stay on the Hindsight server; delete them there when
they are no longer needed. `make_chats.py` holds the invented chats; they are dated back from
the day of the run, so the overview always shows recent ones. `pages/` holds pages
of a person (`author: Demo User`): the one in `home/` is a source of a topic page, the one in
`facts/` is contradicted by a chat, so Spine proposes an edit. That proposal comes from the LLM;
if it is missing, `record.py` stops there. The recording approves a chat and confirms that edit
for real: run `setup` again before the next one.
