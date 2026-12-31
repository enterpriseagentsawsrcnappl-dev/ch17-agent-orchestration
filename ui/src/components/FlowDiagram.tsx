/** Animated SVG of the request path. Pure CSS animation; disabled by prefers-reduced-motion in index.css. */

/** Seven steps across the top row. Centres are 133 units apart, so boxes never overlap. */
const NODES = [
  { id: 'client', x: 70, label: 'Analyst or approver' },
  { id: 'api', x: 203, label: 'REST API :19017' },
  { id: 'orch', x: 336, label: 'Orchestrator' },
  { id: 'retrieve', x: 469, label: 'retrieve' },
  { id: 'reason', x: 602, label: 'reason' },
  { id: 'approve', x: 735, label: 'approve (gate)' },
  { id: 'answer', x: 868, label: 'answer' },
];

const TOP = 56;
const MID_Y = TOP + 24;
const BOX_W = 116;

export function FlowDiagram() {
  return (
    <figure className="flow-wrap" aria-label="Request flow diagram">
      <svg className="arch-svg flow-svg" viewBox="0 0 940 240" role="img" aria-labelledby="flow-title flow-desc">
        <title id="flow-title">Research run flow</title>
        <desc id="flow-desc">An analyst calls the API; the orchestrator runs retrieve, reason, approve and answer in LangGraph, with a checkpoint after each node.</desc>
        {NODES.slice(0, -1).map((n, i) => (
          <line key={`l-${n.id}`} className="flow-line" x1={n.x + BOX_W / 2} y1={MID_Y} x2={NODES[i + 1].x - BOX_W / 2} y2={MID_Y} />
        ))}
        {NODES.map((n, i) => (
          <g key={n.id} className="flow-node" style={{ animationDelay: `${i * 0.25}s` }}>
            <rect x={n.x - BOX_W / 2} y={TOP} width={BOX_W} height={48} rx={12} className="flow-box" />
            <text x={n.x} y={TOP + 29} textAnchor="middle" className="flow-text">{n.label}</text>
          </g>
        ))}
        {[0, 1, 2].map((k) => (
          <circle key={`dot-${k}`} r={6} cy={MID_Y} cx={NODES[0].x} className="flow-dot" style={{ animationDelay: `${k * 2.4}s` }} />
        ))}
        {/* Checkpoint store hangs under the reason node. */}
        <line className="flow-link" x1={602} y1={TOP + 48} x2={602} y2={150} />
        <rect x={502} y={150} width={200} height={44} rx={12} className="flow-store" />
        <text x={602} y={177} textAnchor="middle" className="flow-text">Checkpoint after each node</text>
        {/* Strands runs the same steps as an alternative path from the orchestrator. */}
        <line className="flow-link flow-link-alt" x1={336} y1={TOP + 48} x2={336} y2={150} />
        <rect x={236} y={150} width={200} height={44} rx={12} className="flow-store flow-store-alt" />
        <text x={336} y={177} textAnchor="middle" className="flow-text">Strands adapter (same steps)</text>
      </svg>
      <figcaption className="small muted">
        Each run pulses through the steps. A gated run stops at approve until a decision is recorded.
      </figcaption>
    </figure>
  );
}
