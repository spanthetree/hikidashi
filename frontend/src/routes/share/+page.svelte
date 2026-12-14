<script lang="ts">
  import { onMount } from "svelte";
  import { page } from "$app/state";
  import { addLink, getItem, getProgress, retryFetch } from "#lib/api.js";
  import Topbar from "#lib/components/Topbar.svelte";
  import { stageLabel } from "#lib/i18n.js";
  import { m } from "#lib/paraglide/messages.js";
  import { sharedText } from "#lib/share.js";
  import type { ItemDetail, StageProgress } from "#lib/types.js";

  /* Where the phone's share sheet lands (the manifest's share_target, #52):
     shared from the Instagram app, the reel goes into your library and the
     workers fetch it. Signed out, api() goes to sign in and comes back here
     with the same query, so nothing shared is lost. Then it follows the reel
     through the stages until there is nothing left to wait for (#166). */
  const POLL_MS = 2000;

  let status = $state<"adding" | "added" | "had" | "none" | "failed">("adding");
  let shortcode = $state("");
  let error = $state("");
  let stages = $state<StageProgress[]>([]);
  let item = $state<ItemDetail | null>(null);
  let retrying = $state(false);

  const busy = $derived(stages.some((s) => s.state === "running" || s.state === "waiting" || s.state === "off"));
  const fetchFailed = $derived(stages[0]?.state === "failed" ? stages[0] : null);
  const off = $derived(stages.filter((s) => s.state === "off").map((s) => stageLabel(s.stage)));
  const ready = $derived(stages.length > 0 && !busy && !fetchFailed);

  let timer: ReturnType<typeof setTimeout> | undefined;

  async function poll() {
    clearTimeout(timer);
    if (!shortcode || document.hidden) return;
    try {
      stages = (await getProgress(shortcode)).stages;
      if (!item && stages[0]?.state === "done") item = await getItem(shortcode);
    } catch {
      // A blip: try again next round.
    }
    if (busy || !stages.length) timer = setTimeout(poll, POLL_MS);
  }

  async function retry() {
    retrying = true;
    try {
      await retryFetch(shortcode);
    } catch (err) {
      error = (err as Error).message;
    }
    retrying = false;
    void poll();
  }

  onMount(() => {
    void (async () => {
      const text = sharedText(page.url.searchParams);
      if (!text) { status = "none"; return; }
      try {
        const r = await addLink(text);
        shortcode = r.shortcode;
        status = r.added ? "added" : "had";
        void poll();
      } catch (err) {
        error = (err as Error).message;
        status = "failed";
      }
    })();
    // No polling while the app is in the background; catch up on return.
    const visibility = () => { if (!document.hidden) void poll(); };
    document.addEventListener("visibilitychange", visibility);
    return () => { clearTimeout(timer); document.removeEventListener("visibilitychange", visibility); };
  });
</script>

<svelte:head><title>{m.share_title()} · Hikidashi</title></svelte:head>

<Topbar account={false} />

<main class="page share">
  <h1>{m.share_title()}</h1>
  <p role="status">
    {#if status === "adding"}{m.add_link_adding()}
    {:else if status === "none"}{m.share_none()}
    {:else if status === "failed"}<span class="err">{m.add_link_failed({ error })}</span>
    {:else if fetchFailed}<span class="err">{m.share_fetch_failed({ reason: fetchFailed.reason ?? "" })}</span>
    {:else if ready}{m.share_ready()}
    {:else if stages[0]?.state === "done"}{m.share_working()}
    {:else if status === "had"}{m.add_link_had()}
    {:else}{m.add_link_added()}{/if}
  </p>

  {#if item}
    <a class="reel" href={`/item/${encodeURIComponent(shortcode)}`}>
      {#if item.thumb}<img src={item.thumb} alt="" />{/if}
      <span>
        {#if item.author}<b>@{item.author}</b>{/if}
        {#if item.caption}<span class="caption">{item.caption}</span>{/if}
      </span>
    </a>
  {/if}

  <!-- After a failed fetch the later stages have nothing to work on: no ticks. -->
  {#if stages.length && !fetchFailed}
    <ol class="stages" aria-label={m.pl_stages()}>
      {#each stages as s (s.stage)}
        <li class={s.state}>
          <span class="mark" aria-hidden="true">{s.state === "done" ? "✓" : s.state === "failed" ? "✕" : ""}</span>
          <span class="name">{stageLabel(s.stage)}</span>
          <span class="state">
            {#if s.state === "failed"}{s.reason ?? m.share_state_failed()}
            {:else if s.state === "running"}{m.share_state_running()}
            {:else if s.state === "waiting"}{m.share_state_waiting()}
            {:else if s.state === "off"}{m.share_state_off()}
            {:else}{m.share_state_done()}{/if}
          </span>
        </li>
      {/each}
    </ol>
    {#if off.length}<p class="hint">{m.share_no_worker({ stages: off.join(", ") })}</p>{/if}
  {/if}

  <p class="links">
    {#if fetchFailed}
      <button class="btn primary" disabled={retrying} onclick={retry}>{m.share_retry()}</button>
    {/if}
    {#if shortcode}
      <a class="btn" class:primary={!fetchFailed} href={`/item/${encodeURIComponent(shortcode)}`}>{m.add_link_open()}</a>
    {/if}
    <a class="btn" href="/">{m.share_library()}</a>
  </p>
</main>

<style>
  .share { max-width: 420px; padding-top: 48px; }
  .links { display: flex; gap: 8px; flex-wrap: wrap; }
  .err { color: var(--risk); }
  .hint { color: var(--muted); font-size: 0.9em; }
  .reel { display: flex; gap: 12px; align-items: center; color: inherit; text-decoration: none; margin-bottom: 16px; }
  .reel img { width: 64px; height: 64px; object-fit: cover; border-radius: 6px; flex: none; }
  .reel .caption { display: -webkit-box; -webkit-line-clamp: 2; line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
  .reel b { display: block; }
  .stages { list-style: none; padding: 0; margin: 0 0 16px; }
  .stages li { display: grid; grid-template-columns: 20px 1fr auto; gap: 10px; align-items: center; padding: 6px 0; }
  .stages .state { color: var(--muted); font-size: 0.9em; text-align: right; }
  .stages .failed .state { color: var(--risk); }
  .mark { width: 14px; height: 14px; display: grid; place-items: center; font-size: 12px; }
  .done .mark { color: var(--ok); }
  .failed .mark { color: var(--risk); }
  .waiting .mark, .off .mark { border: 2px solid var(--muted); border-radius: 50%; width: 10px; height: 10px; opacity: 0.5; }
  .running .mark { border: 2px solid var(--accent); border-right-color: transparent; border-radius: 50%; width: 10px; height: 10px; animation: spin 0.8s linear infinite; }
  .waiting .name, .off .name { color: var(--muted); }
  @keyframes spin { to { transform: rotate(360deg); } }
  @media (prefers-reduced-motion: reduce) { .running .mark { animation: none; } }
</style>
