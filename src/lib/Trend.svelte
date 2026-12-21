<script>
  import { scaleLinear, line, area, curveLinear } from 'd3';
  import { SLATE, ROSE, INK, SOFT, LINE, pct } from './words.js';
  let { series } = $props();

  const names = { one: 'One condition', two: 'Two or more' };
  const colors = { one: SLATE, two: ROSE };
  let width = $state(720);
  let at = $state(null);
  const height = 280;
  const narrow = $derived(width < 520);
  const x = $derived(scaleLinear([2016, 2025], [38, width - (narrow ? 14 : 112)]));
  const y = scaleLinear([10, 20], [height - 30, 14]);
  const stroke = $derived(line().x((d) => x(d.year)).y((d) => y(d.percent)).curve(curveLinear));
  const band = $derived(area().x((d) => x(d.year)).y0((d) => y(d.low)).y1((d) => y(d.high)));
  const years = $derived(narrow ? [2016, 2019, 2022, 2025] : series[0].points.map((p) => p.year));

  function move(event) {
    const box = event.currentTarget.getBoundingClientRect();
    at = Math.max(2016, Math.min(2025, Math.round(x.invert(event.clientX - box.left))));
  }
  function key(event) {
    if (event.key !== 'ArrowLeft' && event.key !== 'ArrowRight') return;
    event.preventDefault();
    at = Math.max(2016, Math.min(2025, (at ?? 2025) + (event.key === 'ArrowLeft' ? -1 : 1)));
  }
  const read = $derived(
    at === null ? null : series.map((s) => ({ key: s.key, ...s.points.find((p) => p.year === at) })),
  );
</script>

<div class="legend">
  {#each series as s}<span><i style:background={colors[s.key]}></i>{names[s.key]}</span>{/each}
</div>
<div bind:clientWidth={width}>
  <!-- svelte-ignore a11y_no_noninteractive_tabindex, a11y_no_noninteractive_element_interactions -->
  <svg {width} {height} role="img" tabindex="0" onpointermove={move} onpointerleave={() => (at = null)} onkeydown={key}
    aria-label="Annual prevalence of one chronic condition and of two or more, 2016 to 2025. Use the arrow keys to read each year.">
    {#each [10, 15, 20] as v}
      <line x1="34" x2={x(2025)} y1={y(v)} y2={y(v)} stroke={LINE} stroke-width="0.7" />
      <text x="0" y={y(v) + 4} fill={SOFT}>{v}%</text>
    {/each}
    <line x1={x(2021.5)} x2={x(2021.5)} y1="14" y2={height - 30} stroke={SOFT} stroke-width="0.6" stroke-dasharray="2 4" />
    {#each series as s}
      <path d={band(s.points)} fill={colors[s.key]} opacity="0.12" />
      <path d={stroke(s.points)} fill="none" stroke={colors[s.key]} stroke-width="1.1" />
      {#each s.points as p}<circle cx={x(p.year)} cy={y(p.percent)} r="2" fill={colors[s.key]} />{/each}
      {#if !narrow}<text x={x(2025) + 10} y={y(s.points[9].percent) + 4} fill={INK}>{names[s.key]}</text>{/if}
    {/each}
    {#each years as year}<text x={x(year)} y={height - 10} text-anchor="middle" fill={SOFT}>{year}</text>{/each}
    {#if at !== null}<line x1={x(at)} x2={x(at)} y1="14" y2={height - 30} stroke={INK} stroke-width="0.5" />{/if}
  </svg>
</div>
<p class="readout" aria-live="polite">
  {#if read}
    {at}:
    {#each read as r, i}{names[r.key].toLowerCase()} {pct(r.percent)} (95% interval {r.low.toFixed(1)} to {r.high.toFixed(1)}){i === 0 ? '; ' : '.'}{/each}
  {:else}
    Shaded bands are 95% intervals. The dashed line marks the start of the 2022 survey. Point to a year, or use the arrow keys, to read its values.
  {/if}
</p>

<style>
  svg { display: block; overflow: visible; touch-action: pan-y; }
  svg:focus-visible { outline: 1px solid #3f6c96; outline-offset: 4px; }
  text { font-size: 12px; }
  .legend { display: flex; gap: 18px; font-size: 13px; margin: 10px 0 4px; }
  .legend i { display: inline-block; width: 16px; height: 2px; margin-right: 6px; vertical-align: middle; }
  .readout { font-size: 13px; color: #6b6e73; min-height: 3.4em; margin: 6px 0 0; }
</style>
