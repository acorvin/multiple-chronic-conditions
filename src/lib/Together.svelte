<script>
  import { SLATE, ROSE, INK, SOFT, inline, signed, interval } from './words.js';
  let { conditions, physical } = $props();

  let picked = $state('Asthma');
  let over = $state(null);
  let width = $state(720);
  const row = 30;
  const narrow = $derived(width < 520);
  const left = $derived(narrow ? Math.min(246, width - 80) : 300);
  const names = $derived(conditions.map((c) => c.name));
  const info = $derived(conditions.find((c) => c.name === picked));
  const from = $derived(names.indexOf(picked));
  const at = (i) => i * row + row / 2;
  const color = (name) => (physical.includes(name) ? SLATE : ROSE);
  const room = $derived(width - left - 8);

  function arc(i) {
    const span = Math.abs(at(i) - at(from));
    const reach = left + Math.min(room * 1.3, 40 + span * (narrow ? 0.3 : 0.75));
    return `M${left},${at(from)} C${reach},${at(from)} ${reach},${at(i)} ${left},${at(i)}`;
  }
  const share = (name) => {
    const v = info.with[name]?.percent;
    return v === undefined ? '' : v < 1 ? '<1%' : Math.round(v) + '%';
  };
  const hovered = $derived(over && over !== picked && info.with[over] ? { name: over, ...info.with[over] } : null);
</script>

<label class="pick">
  Condition
  <select bind:value={picked}>
    {#each names as name}<option value={name}>{name}</option>{/each}
  </select>
</label>

<p aria-live="polite">
  {#if info.enough}
    Among children with {inline(picked)}, {Math.round(info.end)}% had at least one other of the eighteen conditions in 2024
    and 2025, compared with {Math.round(info.start)}% in 2016 and 2017.
    {#if info.clear}
      The difference of {signed(info.change)} points (95% interval {interval(info.low, info.high)}) is larger than sampling
      alone would be expected to produce.
    {:else}
      The difference of {signed(info.change)} points (95% interval {interval(info.low, info.high)}) cannot be distinguished
      from sampling variation after allowing for eighteen comparisons.
    {/if}
  {:else}
    Too few families reported {inline(picked)} to estimate what is reported alongside it.
  {/if}
</p>

<div bind:clientWidth={width}>
  <svg {width} height={names.length * row} role="group" aria-label="Share of children with the selected condition who also have each other condition">
    {#if info.enough}
      {#each names as name, i}
        {#if i !== from && info.with[name].percent >= 1}
          <path d={arc(i)} fill="none" stroke={color(name)} stroke-width={0.4 + info.with[name].percent / 9}
            opacity={over && over !== name && over !== picked ? 0.25 : 0.8} />
        {/if}
      {/each}
    {/if}
    {#each names as name, i}
      <g role="button" tabindex="0" aria-pressed={name === picked} aria-label={`${name} ${i === from ? ', selected' : share(name)}`}
        onclick={() => (picked = name)}
        onkeydown={(e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); picked = name; } }}
        onpointerenter={() => (over = name)} onpointerleave={() => (over = null)}
        onfocus={() => (over = name)} onblur={() => (over = null)}>
        <rect x="0" y={i * row} width={left + 8} height={row} fill="transparent" />
        <text x={left - 58} y={at(i) + 4} text-anchor="end" fill={INK} class:on={i === from}>{name}</text>
        {#if i !== from}<text x={left - 12} y={at(i) + 4} text-anchor="end" fill={SOFT}>{share(name)}</text>{/if}
        <circle cx={left} cy={at(i)} r={i === from ? 4 : 2} fill={i === from ? INK : color(name)} />
      </g>
    {/each}
  </svg>
</div>
<p class="readout" aria-live="polite">
  {#if hovered}
    {hovered.name} is reported for {hovered.percent.toFixed(1)}% of children with {inline(picked)}, plus or minus
    {hovered.half.toFixed(1)} points.
  {:else}
    Percentages are for 2024 and 2025. Slate marks a physical condition and rose a developmental or mental health condition.
    Line weight is proportional to the percentage.
  {/if}
</p>

<style>
  .pick { display: inline-flex; gap: 10px; align-items: center; font-size: 13px; color: #6b6e73; }
  select { font: inherit; font-size: 15px; color: #1f2023; background: #fff; border: 1px solid #e3e4e1; border-radius: 4px; padding: 6px 8px; max-width: 260px; }
  svg { display: block; overflow: visible; }
  text { font-size: 12.5px; }
  text.on { text-decoration: underline; text-underline-offset: 4px; }
  g { cursor: pointer; }
  g:focus-visible { outline: 1px solid #3f6c96; }
  .readout { font-size: 13px; color: #6b6e73; min-height: 3.4em; }
</style>
