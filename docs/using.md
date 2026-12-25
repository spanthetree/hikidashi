# Using Hikidashi

A tour of the web app. [Back to the README](../README.md)

- [The library](#the-library)
- [Adding a reel from your phone](#adding-a-reel-from-your-phone)
- [A reel](#a-reel)
- [Recipes and the shopping list](#recipes-and-the-shopping-list)
- [Places and the map](#places-and-the-map)
- [From an AI assistant](#from-an-ai-assistant)
- [The pipeline and logs](#the-pipeline-and-logs)
- [Settings](#settings)

## The library

- **The sidebar** is a rail of icons that opens on hover; the pin at its top
  keeps it open. **Videos** and **Images**, under Library, narrow whatever you
  are looking at (a collection, a tag, Recipes) to reels or to photo posts.
- **Search** matches what a reel says, shows on screen and has in its caption,
  and what it means: "a vegetarian sandwich" finds a reel captioned
  *Portobello banh mi*. [Search](search.md) explains how results are ranked.
- **Filters** by tag, game, collection and hashtag combine with each other and
  with the search; each one you pick narrows the rest. The tags, games,
  collections and hashtags on a reel are links to more of the same.
- **Every view is a URL.** The search, the filters and the open reel are in
  the address bar, so a view can be bookmarked or shared and the back button
  works.
- **Export**, above the grid, downloads what the grid shows
  ([exports](export.md)).

## Adding a reel from your phone

New saves don't have to wait for the next export. Three ways to add one now;
each adds it to your library only, and the workers fetch it as they would a
reel from an export. Adding one you already have changes nothing, and a later
export only moves its save time back to when you saved it on Instagram.

- **Share it.** Install Hikidashi on your phone (Android: Chrome's menu,
  **Install app** or **Add to Home screen**). It then shows up in the share
  sheet: in the Instagram app, **Share**, then **Hikidashi**. Browsers only
  install a site served over HTTPS ([HTTPS](accounts.md#https)). The page
  that opens follows the reel through each step (fetch, transcribe, tag and
  so on) and says when it is ready, or why it failed. You don't have to
  wait: it carries on if you close it.
- **Add by link.** **Import**, above the grid, has a field for one link at a
  time. Paste a post or reel's link, or the whole message an app copied with
  it in.
- **An iOS Shortcut.** iPhones don't offer installed web apps in the share
  sheet, so a Shortcut posts the link instead. Make an API token with
  **write:library** on your account page ([tokens](accounts.md#api-tokens)),
  then a Shortcut that receives **URLs and Text** from the share sheet,
  with one **Get Contents of URL** action:
  - URL: `https://<your server>/api/items`, method **POST**
  - Header: `Authorization` = `Bearer <your token>`
  - Request body **JSON**: `url` = **Shortcut Input**

  The same request works from any script:
  `curl -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" -d '{"url":"https://www.instagram.com/reel/…/"}' https://<your server>/api/items`.

Only Instagram links for now.

## Ask your library

With something typed in the search box, **Ask** at the end of it takes it as a
question:
"How long does that sourdough proof for?", "What were the ramen places in
Tokyo I saved?". The answer comes from your own saves only, with each claim
citing the reel it came from as a numbered link that opens the reel, at the
line that said it when that is known. When nothing you saved covers it, it
says so rather than guess.

Your AI model answers: your hosted API if your reels use one, else an Ollama
of your own set under **AI providers** (it needs no switch: nothing leaves
your network), else the Ollama at `OLLAMA_URL`. On a CPU an answer can take a
minute
([ADR 0021](adr/0021-the-server-asks-a-model-while-you-wait.md)). Check what
it cites; a model can be wrong.

## Rediscover

Above the grid, when nothing is chosen, two strips bring old saves back: **On
this day**, saved on today's date in earlier years, and **Never opened**, the
oldest saves you have not opened here yet. Each hides until tomorrow with its
×. Whether you opened a reel is yours alone; nobody else sees it.

**Shuffle** opens a random reel from whatever the grid is showing, so a
filter or a search narrows it. **Another** in its sheet picks again.

## A reel

Open a reel to watch it (muted and looped) beside its caption, transcript and
on-screen text.
On a phone the reel opens as a sheet from the bottom, the video above the
text. Swipe down on the video and it takes the whole sheet; swipe down again
to close it, or up to bring the text back.

<img src="demo/sheet.webp" alt="A woodturning reel open on the demo library, in dark mode: the video beside its length, likes and size, its caption, the model's summary and keywords, its tag Home and DIY, its collection and hashtags." width="640">

From its sheet you can:

- change its tag. Your choice always wins over the model's, and is never
  overwritten;
- confirm or name the video game a gaming reel shows;
- follow the addresses in its caption to Google Maps;
- read the transcript line by line, once a reel has been transcribed since
  0.25: the line playing lights up, and pressing one plays from there. A
  search that matched what was said opens the reel at that line;
- see where else you saved the same video, under **Also saved as**: a repost,
  or the same reel from another account, whose caption may say more. **Not
  the same** splits a wrong match for good. To show a reel and its reposts
  as one card in the grid, tick it on your Account page;
- open one of the reels **More like this**: the closest in meaning in your
  library, from the same vectors as search;
- export it, or copy it as Markdown;
- **Try fetching again**, if its download failed;
- **Remove** it from your library. Anyone else who saved it keeps it; once
  nobody has, its video and thumbnail are deleted.

## Recipes and the shopping list

**Recipes**, in the sidebar, shows only the reels with a recipe, each led by the
dish and how long it takes. Filter by time, by ingredient, or by what a recipe
leaves out: "with chicken, without dairy". Open one for an ingredient
checklist and numbered steps next to the video, with **Add to shopping list**,
**Edit**, **Use the model's version** and **Not a recipe**.

<img src="demo/recipe.webp" alt="A pork roast recipe open in light mode: the video beside serves 4, 20 minutes, a checklist of five ingredients and six numbered steps read from the voiceover, with Add to shopping list, Edit and Not a recipe." width="640">

A recipe marked **incomplete** says where the rest is: the page its caption
links to, the creator's profile, or the keyword to comment for it. When the
caption links to the recipe's own page, Hikidashi fetches it from there the
first time you open it, and shows that recipe instead, with a link to the
page. `HIKIDASHI_RECIPE_FETCH=off` turns that off ([ADR 0020](adr/0020-fetch-incomplete-recipes.md)).

Recipes are written in English whatever language the reel speaks, and
translated into the app's other languages as they are read, by the same model.
Read the app in Japanese and you see the translation; **Show the original**
switches back. A recipe you corrected is translated at once if you have a
hosted API or an Ollama of your own set up under **AI providers**, and
otherwise shown as you wrote it.

**Select** picks several recipes at once; with a filter on, **Add all** adds
every recipe it shows. **Shopping list**, in the sidebar, merges their
ingredients by aisle, folds away pantry staples, and can be shared or copied
as text.

To cook from a recipe in a recipe manager, export it to Mealie, Tandoor or
Paprika ([exports](export.md#recipes)).

## Places and the map

**Places**, under Library, lists every reel whose caption names a place: an
address, or a 📍 pin. **Map** draws them: pins beside a list that narrows as
you pan, with each reel's thumbnail a click away. **Restaurants** and
**Travel** narrow both to reels tagged Food or Travel. Every filter applies,
so searching "ramen" shows the ramen places, and **Near me**, or a city you
type, sorts them by distance.

The list needs nothing set up. The map needs each place looked up on a
geocoder, which sends the place's text off the machine, so it is off until you
choose one in `.env` and restart:

```bash
HIKIDASHI_GEOCODER=public                  # OpenStreetMap's Nominatim, one place a second
HIKIDASHI_GEOCODER=http://nominatim:8080   # or your own
```

From then on the server looks up the places new reels name as they arrive:
straight away for an import through the web, and within five minutes
(`HIKIDASHI_LOCATE_EVERY`) for one from the command line. `./hikidashi
places` does it on demand, and `HIKIDASHI_GEOCODER=public ./hikidashi places`
tries a geocoder for one run. Under Docker, `localhost` is the container
itself: reach your own Nominatim by its compose service name or
`host.docker.internal`.

Each place is looked up once and remembered. A place the geocoder is unsure of
stays off the map rather than land in the wrong country, and the map says how
many it leaves out.

**Map tiles also leave your machine.** The browser draws the map from
OpenStreetMap's tile servers, which see the area you look at. Set
`HIKIDASHI_TILES` to a tile server of your own to keep that local, and
`HIKIDASHI_TILES_ATTRIBUTION` to the credit its data requires.

Over plain HTTP, browsers don't allow **Near me**; it works over HTTPS and on
`localhost`.

## From an AI assistant

Claude, and any other client that speaks
[MCP](https://modelcontextprotocol.io), can search your library and answer
from it: "that ramen place in Osaka I saved last year", "a pasta I saved that
takes under 20 minutes and has no nuts". It can read, and change nothing.

> **What leaves your machine:** whatever the assistant looks up goes to the AI
> provider it uses. That is summaries, tags, recipes and places, and the full
> caption, transcript or on-screen text when it asks for them.

1. Make an API token with **read:library** on your account page
   ([tokens](accounts.md#api-tokens)), or with
   `./hikidashi token make assistant --user alice --scope read:library`.
   Without accounts (`HIKIDASHI_AUTH=none`) you need none: leave the token out.
2. Connect the client, in one of two ways.

   **It can call a URL.** Give it `/mcp` on your server. In Claude Code:

   ```bash
   claude mcp add --transport http hikidashi http://localhost:8080/mcp \
     --header "Authorization: Bearer hk_api_…"
   ```

   **It starts a program** (Claude Desktop's `claude_desktop_config.json`, and
   most others). Use `hikidashi mcp`, from a checkout:

   ```json
   {
     "mcpServers": {
       "hikidashi": {
         "command": "/path/to/hikidashi/hikidashi",
         "args": ["mcp"],
         "env": { "HIKIDASHI_API_TOKEN": "hk_api_…" }
       }
     }
   }
   ```

   It asks the server on this machine. For one elsewhere, use
   `"args": ["--uv", "mcp", "--server", "http://nas.lan:8080"]`; this needs uv,
   but not the rest of Hikidashi's setup.

The server has to be running. A token lasts 30 days at most: when the assistant
reports a 401, make a new one and put it in the same place.

| Tool | What it answers |
|---|---|
| `search_saves` | saves matching words or a description, by tag, collection, video or image |
| `get_save` | one save: summary, tags, recipe, places; caption, transcript and on-screen text on request |
| `list_recipes` | recipes with and without ingredients, within a time |
| `list_places` | places on the map, nearest first to a town or address if you name one |
| `list_tags`, `list_collections` | what there is to narrow by |

### Things to ask

Ask in your own words, in any language the assistant speaks; it picks the
tools. Naming Hikidashi, or "my saves", tells it where to look.

| Ask | What it uses |
|---|---|
| "Find the reel I saved about fixing a squeaky floor, and tell me what it says to do." | `search_saves`, then `get_save` for the transcript |
| "What have I saved lately? Group the last 30 by theme." | `search_saves` with no words: the newest first |
| "What can I cook from my saves with chicken and no dairy?" | `list_recipes` |
| "Plan four dinners from my saved recipes, with one shopping list sorted by aisle." | `list_recipes`, then `get_save` for each |
| "Halve the brownie recipe I saved, with the amounts in grams." | `search_saves`, then `get_save` |
| "I have a day in Kyoto. Which places I saved are there, and in what order should I visit them?" | `list_places`, once [the map](#places-and-the-map) is set up |
| "Compare what my saved videos say about sourdough starters. Where do they disagree?" | `search_saves`, then `get_save` for each transcript |
| "Which of my categories are the biggest, and what is in the largest?" | `list_tags`, then `search_saves` |

With other tools connected, an assistant can carry an answer further: put the
four dinners in your calendar, or write the Kyoto day to a note. Those go
through the other tools. Hikidashi itself stays read-only, so "tag these" or
"add this link" won't work here; do that in the app.

For a question that needs many saves, say how many to read ("the ten best
matches"): one search returns 100 at most, and each transcript is more text for
the assistant to take in.

### Good to know

- **Ingredients are whole words or groups.** "egg" doesn't match "eggs", so an
  assistant is told to leave things out by group (Eggs, Dairy, Nuts, …). Read
  the recipe yourself before relying on that for an allergy.
- **A time limit leaves out recipes that don't say how long they take**, and
  many posts don't. If "under 30 minutes" finds little, ask without it and let
  the assistant judge from the steps.
- **"Near" needs the geocoder** ([the map](#places-and-the-map)): the place you
  name is looked up there. With none set up, the assistant is told so. It can
  still list places already on the map, with their addresses.
- **Behind a signing-in proxy**, let `/mcp` through for requests with an
  `Authorization` header.
- Hosted apps that connect only through OAuth can't use it.

## The pipeline and logs

**Pipeline**, opened from the worker status at the foot of the sidebar, shows
each worker and, for every stage, what is ready, waiting, in progress and
failed, with **Retry** for failures. It is also where an admin makes the
tokens for [workers on other machines](remote-workers.md). **Logs**, from
there, shows the server's and the workers' logs live, filterable to warnings
and errors. With accounts on, both are for admins only.

<img src="demo/pipeline.webp" alt="The Pipeline page in dark mode: the worker nas running fetch and embed, checked in seconds ago; a form to make a token for a worker on another machine; and the API tokens." width="640">

## Settings

The menu at the top right picks the theme: Hikidashi by default (paper, ink
and vermilion, after the logo), or cyberpunk, SynthWave or retrofuture; light,
dark or the system's choice; and pixel art, which redraws any theme, its icons
and the logo in pixels. These are remembered in the browser.

<img src="demo/themes.webp" alt="The library in four looks: Hikidashi in light, cyberpunk in dark, SynthWave in dark with pixel art on, and retrofuture in light." width="640">

It also leads to **Your account**: your Instagram @handle, your password, API
tokens, the export form and, for admins, invitations and accounts
([accounts](accounts.md)).

The interface is in English and Japanese. It follows the browser's language,
or the switcher at the foot of the sidebar. Japanese searches find Japanese
captions and, through the multilingual embeddings, English reels on the same
subject.

<img src="demo/japanese.webp" alt="The recipes view in Japanese: 18 recipes, each with its time and ingredient count, and the toolbar's sort, export and import in Japanese." width="640">
