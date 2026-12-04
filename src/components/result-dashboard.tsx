type IntervalResult = {
  delta_auroc: number;
  ci95: [number, number];
  interpretation: string;
  repeat_deltas: number[];
  practical_gain_benchmark?: number;
  bootstrap_successful_resamples?: number;
};

type ModelResult = {
  auroc: number;
  pr_auroc: number;
  brier: number;
  calibration_intercept: number;
  calibration_slope: number;
};

type RobustnessResult = {
  primary: IntervalResult;
};

export type ResearchResults = {
  status: string;
  answer: string;
  primary: IntervalResult | null;
  models: Record<string, ModelResult>;
  update_transport: {
    paired_delta_auroc: {
      estimate: number;
      ci95: [number, number];
      interpretation: string;
    };
  } | null;
  robustness: Record<string, RobustnessResult>;
  important_false_negative_rows?: number;
  scope: string;
  provenance?: {
    protocol_lock_sha256: string;
    g3_feature_lock_sha256: string;
    g4_prediction_lock_sha256: string;
  };
};

const signed = (value: number, digits = 3) => `${value >= 0 ? "+" : ""}${value.toFixed(digits)}`;

const analysisNames: Record<string, string> = {
  vmost_vs_vno: "vMost versus vNo",
  stratified_random: "Optimistic random split",
  class_balanced: "Class-balanced learner",
};

export function ResultDashboard({
  data,
  downloads,
}: {
  data: ResearchResults;
  downloads: ReadonlyArray<readonly [filename: string, label: string]>;
}) {
  if (data.status !== "complete" || !data.primary) return null;

  const transport = data.update_transport?.paired_delta_auroc;
  const [lower, upper] = data.primary.ci95;
  const benchmark = data.primary.practical_gain_benchmark ?? 0.03;
  const axisMin = Math.floor((Math.min(-0.1, lower, data.primary.delta_auroc) - 0.01) * 100 + 1e-9) / 100;
  const axisMax = Math.ceil((Math.max(0.1, upper, data.primary.delta_auroc, benchmark) + 0.01) * 100 - 1e-9) / 100;
  const toPosition = (value: number) => ((value - axisMin) / (axisMax - axisMin)) * 100;
  const effectLeft = toPosition(data.primary.delta_auroc);
  const intervalLeft = toPosition(lower);
  const intervalRight = toPosition(upper);
  const zeroLeft = toPosition(0);
  const benchmarkLeft = toPosition(benchmark);

  return (
    <section className="section results-section" id="results" aria-labelledby="results-heading">
      <div className="section-shell">
        <div className="results-lead">
          <div>
            <span className="eyebrow eyebrow--light">Frozen research answer</span>
            <h2 id="results-heading">AUROC change with frozen MAMMAL: {signed(data.primary.delta_auroc, 4)}</h2>
          </div>
          <p>{data.primary.interpretation}</p>
        </div>

        <div className="effect-card">
          <div className="effect-number">
            <span>Primary paired change</span>
            <strong>{signed(data.primary.delta_auroc, 4)}</strong>
            <small>95% CI {signed(lower, 4)} to {signed(upper, 4)}</small>
          </div>
          <div className="effect-plot" role="img" aria-label={`Delta AUROC ${signed(data.primary.delta_auroc, 4)}, 95% confidence interval ${signed(lower, 4)} to ${signed(upper, 4)}. Practical-gain benchmark ${signed(benchmark, 2)}.`}>
            <div className="effect-labels">
              <span className="effect-label-start">{signed(axisMin, 2)}</span>
              <span style={{ left: `${zeroLeft}%` }}>0</span>
              <span style={{ left: `${benchmarkLeft}%` }}>{signed(benchmark, 2)}</span>
              <span className="effect-label-end">{signed(axisMax, 2)}</span>
            </div>
            <div className="effect-axis">
              <i className="effect-zero" style={{ left: `${zeroLeft}%` }} />
              <i className="effect-benchmark" style={{ left: `${benchmarkLeft}%` }} />
              <span data-testid="effect-interval" className="effect-interval" style={{ left: `${intervalLeft}%`, width: `${intervalRight - intervalLeft}%` }} />
              <b className="effect-point" style={{ left: `${effectLeft}%` }} />
            </div>
            <small>Complete-scaffold paired bootstrap{data.primary.bootstrap_successful_resamples && ` · ${data.primary.bootstrap_successful_resamples.toLocaleString("en-US")} resamples`}</small>
          </div>
        </div>

        <div className="result-grid">
          {Object.entries(data.models).map(([model, metrics]) => (
            <article className={`result-model result-model--${model.toLowerCase()}`} key={model}>
              <span>Model {model}</span>
              <strong>{metrics.auroc.toFixed(3)}</strong>
              <small>mean development AUROC</small>
              <dl>
                <div><dt>Average precision</dt><dd>{metrics.pr_auroc.toFixed(3)}</dd></div>
                <div><dt>Brier</dt><dd>{metrics.brier.toFixed(3)}</dd></div>
                <div><dt>Calibration intercept</dt><dd>{metrics.calibration_intercept.toFixed(3)}</dd></div>
                <div><dt>Calibration slope</dt><dd>{metrics.calibration_slope.toFixed(3)}</dd></div>
              </dl>
            </article>
          ))}
        </div>

        <div className="result-secondary-grid">
          {transport && (
            <article className="transport-result">
              <span className="eyebrow">Exploratory release-era transport</span>
              <h3>{signed(transport.estimate, 4)} AUROC</h3>
              <p>95% CI {signed(transport.ci95[0], 4)} to {signed(transport.ci95[1], 4)}. {transport.interpretation}</p>
            </article>
          )}
          <article className="robustness-results">
            <span className="eyebrow">Pre-specified robustness</span>
            <div>
              {Object.entries(data.robustness).map(([key, result]) => (
                <p key={key}><strong>{analysisNames[key] ?? key}</strong><span>{signed(result.primary.delta_auroc)} ({signed(result.primary.ci95[0])} to {signed(result.primary.ci95[1])})</span></p>
              ))}
            </div>
          </article>
        </div>

        <div className="result-boundary">
          {data.important_false_negative_rows !== undefined && <strong>{data.important_false_negative_rows} model-drug rows in the false-negative audit</strong>}
          <p>{data.scope}</p>
          {data.provenance && (
            <details>
              <summary>Show frozen lineage</summary>
              <code>Protocol {data.provenance.protocol_lock_sha256}</code>
              <code>G3 {data.provenance.g3_feature_lock_sha256}</code>
              <code>G4 {data.provenance.g4_prediction_lock_sha256}</code>
            </details>
          )}
        </div>

        {downloads.length > 0 && (
          <nav className="result-downloads" aria-label="Download research materials">
            {downloads.map(([filename, label]) => (
              <a key={filename} href={`/results/${filename}`} download>{label}</a>
            ))}
          </nav>
        )}
      </div>
    </section>
  );
}
