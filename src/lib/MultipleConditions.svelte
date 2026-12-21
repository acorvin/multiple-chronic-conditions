<script>
  import data from './data.json';
  import Trend from './Trend.svelte';
  import Together from './Together.svelte';
  import { one, pct, signed, interval } from './words.js';
  let { title = false } = $props();

  const { any, two, series, conditions, definitions, before2022, slopeWithStep, physical } = data;
  const single = data.one;
  const spread = definitions.map((d) => d.two.change);
</script>

<article>
  {#if title}<h1>More US Children Now Live With Multiple Chronic Conditions</h1>{/if}
  <p class="lead">
    I wanted to know whether more children in the United States are living with a chronic illness. In the National Survey
    of Children's Health, the share of children ages 3 to 17 with at least one of eighteen conditions went from {pct(any.start)}
    in 2016 and 2017 to {pct(any.end)} in 2024 and 2025, an estimated {one(any.start_millions)} million children at the start
    and {one(any.end_millions)} million at the end.
  </p>
  <p>
    The net increase is entirely among children reported to have two or more of these conditions. Their share rose from
    {pct(two.start)} to {pct(two.end)}, or from {one(two.start_millions)} million to {one(two.end_millions)} million children,
    while the share with exactly one was essentially unchanged, at {pct(single.start)} and {pct(single.end)}.
  </p>

  <h2>Annual prevalence</h2>
  <Trend {series} />

  <h2>Conditions reported together</h2>
  <p>
    Select a condition to see which of the others are reported for the same children, and how often a child with it has
    at least one more.
  </p>
  <Together {conditions} {physical} />

  <h2>Sensitivity to the definition</h2>
  <p>
    Some labels can describe the same difficulty twice, which would inflate a count of conditions. The table repeats the
    comparison with overlapping labels combined and with single conditions removed. Under every version the share with two
    or more rose, by {one(Math.min(...spread))} to {one(Math.max(...spread))} points, and the share with exactly one did not
    clearly change.
  </p>
  <div class="scroll">
    <table>
      <thead>
        <tr><th>Definition</th><th>One condition, change in points</th><th>Two or more, change in points</th></tr>
      </thead>
      <tbody>
        {#each definitions as d}
          <tr>
            <td>{d.label}</td>
            <td>{signed(d.one.change)} <span class="small">({interval(d.one.low, d.one.high)})</span></td>
            <td>{signed(d.two.change)} <span class="small">({interval(d.two.low, d.two.high)})</span></td>
          </tr>
        {/each}
      </tbody>
    </table>
  </div>
  <p class="small">Change from 2016 and 2017 to 2024 and 2025, with 95% intervals.</p>

  <h2>The 2022 survey</h2>
  <p>
    The share of children with any condition was close to flat before 2022 and then rose between the 2021 and 2022 surveys,
    and I cannot tell from this survey how much of that step reflects children and how much reflects the way parents
    answered. The result for multiple conditions depends less on it, since the share with two or more had already risen by
    {one(before2022.value)} points from 2016 and 2017 to 2020 and 2021, and a trend of {slopeWithStep.value.toFixed(2)} points
    a year remains when 2022 is allowed its own one-time jump.
  </p>

  <h2>Limitations</h2>
  <p>
    These are parents' reports of what a doctor or other provider told them, so the figures combine how many children have a
    condition with how many have had it identified. Different children are sampled each year, which means that the survey
    describes conditions occurring together and cannot show one leading to another.
  </p>
  <p>
    A condition is included only if it was asked about in the same words in all ten years, so allergies, diabetes, obesity
    and long COVID are absent, and a child with one of those and one listed condition is counted here as having one. Nothing
    on this page identifies a cause, and it is not medical advice.
  </p>

  <h2>Methods</h2>
  <p>
    Estimates use the survey weights and account for its stratified sample. The eight physical conditions are asthma,
    frequent or severe headaches, heart condition, epilepsy, blood disorder, cerebral palsy, cystic fibrosis and Down
    syndrome, and the ten developmental and mental health conditions are anxiety, depression, behavior or conduct problems,
    ADHD, autism, developmental delay, learning disability, speech or language disorder, intellectual disability and
    Tourette syndrome. A child with no reported condition and more than two unanswered items is left out. The comparison of
    one condition with several was made after the main results had been seen.
  </p>
  <p class="small">
    Data:
    <a href="https://www.census.gov/programs-surveys/nsch/data/datasets.html">National Survey of Children's Health public use files</a>,
    US Census Bureau, 2016 to 2025.
  </p>
  <footer><span>Source: National Survey of Children's Health</span><span class="site">alexcorvin.io</span></footer>
</article>

<style>
  article { max-width: 720px; margin: 0 auto; color: #1f2023; font-family: 'Geist Variable', 'Geist', system-ui, sans-serif; font-weight: 300; line-height: 1.65; }
  h1 { font-weight: 200; font-size: clamp(30px, 6vw, 44px); line-height: 1.12; margin: 16px 0 18px; }
  h2 { font-weight: 300; font-size: 24px; margin: 56px 0 8px; }
  .lead { font-size: 18px; }
  .small { font-size: 13px; color: #6b6e73; }
  a { color: inherit; }
  .scroll { overflow-x: auto; }
  table { border-collapse: collapse; font-size: 13px; font-variant-numeric: tabular-nums; width: 100%; }
  th, td { text-align: left; font-weight: 300; border-bottom: 1px solid #e3e4e1; padding: 7px 10px 7px 0; vertical-align: top; }
  th { color: #6b6e73; }
  td span { white-space: nowrap; display: inline-block; }
  footer { display: flex; justify-content: space-between; gap: 12px; border-top: 1px solid #e3e4e1; margin-top: 40px; padding-top: 10px; font-family: 'Geist Mono Variable', 'Geist Mono', ui-monospace, monospace; font-size: 11px; letter-spacing: 0.08em; text-transform: uppercase; color: #8b8e93; }
  .site { text-transform: none; }
</style>
