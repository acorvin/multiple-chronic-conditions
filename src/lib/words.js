export const SLATE = '#3f6c96';
export const ROSE = '#c06a85';
export const INK = '#1f2023';
export const SOFT = '#6b6e73';
export const LINE = '#e3e4e1';
export const one = (v) => v.toFixed(1);
export const pct = (v) => v.toFixed(1) + '%';
export const signed = (v) => (v > 0 ? '+' : v < 0 ? '−' : '') + Math.abs(v).toFixed(1);
export const interval = (low, high) => `${signed(low)} to ${signed(high)}`;
export const inline = (name) =>
  /^(ADHD|Down|Tourette)/.test(name) ? name : name[0].toLowerCase() + name.slice(1);
