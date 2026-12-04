import React, { useState, useEffect, useCallback, useMemo, useRef } from 'react';
import { useSearchParams } from 'react-router-dom';
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
  ScatterChart,
  Scatter,
  ReferenceLine,
} from 'recharts';
import {
  GitBranch,
  Settings2,
  Loader2,
  ChevronLeft,
  ChevronRight,
  Play,
  Pause,
  Layers,
  Focus,
  RefreshCw,
  ArrowRight,
} from 'lucide-react';
import { demodApi } from '../api/client';
import './Demodulator.css';

const MORPH_DURATION_MS = 460;
const AUTOPLAY_INTERVAL_MS = 1800;
const CORE_DEMOD_IDS = new Set(['am', 'fm', 'pm', 'ask', 'bpsk', 'fsk', 'qpsk', 'qam16', 'ofdm']);

const easeInOutCubic = (t) =>
  t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;

const canMorphBetweenSteps = (fromStep, toStep) => {
  if (!fromStep || !toStep) return false;
  if (!fromStep.x?.length || !toStep.x?.length) return false;
  if (fromStep.x.length !== toStep.x.length) return false;
  const last = fromStep.x.length - 1;
  return (
    Math.abs(fromStep.x[0] - toStep.x[0]) < 1e-6 &&
    Math.abs(fromStep.x[last] - toStep.x[last]) < 1e-6
  );
};

const interpolateStep = (fromStep, toStep, progress) => {
  const eased = easeInOutCubic(progress);
  const toSeriesList = Array.isArray(toStep?.series) ? toStep.series : [];
  const fromSeriesList = Array.isArray(fromStep?.series) ? fromStep.series : [];
  const morphedSeries = toSeriesList.map((targetSeries, idx) => {
    const sourceSeries = fromSeriesList[idx];
    const targetData = Array.isArray(targetSeries?.data) ? targetSeries.data : [];
    const sourceData = Array.isArray(sourceSeries?.data) ? sourceSeries.data : [];
    const hasMatchingSource = sourceData.length === targetData.length;
    const blendedData = targetData.map((targetVal, i) => {
      if (targetVal === null || targetVal === undefined) {
        return targetVal;
      }
      const startVal = hasMatchingSource ? (sourceData[i] ?? 0) : 0;
      return startVal + (targetVal - startVal) * eased;
    });
    return {
      ...targetSeries,
      data: blendedData,
    };
  });

  return {
    ...toStep,
    series: morphedSeries,
  };
};

const StepChart = ({ step, xLabel, height = 380, stepKey }) => {
  const stepSeries = useMemo(() => (Array.isArray(step?.series) ? step.series : []), [step]);

  const chartData = useMemo(() => {
    if (!step || !Array.isArray(step.x) || stepSeries.length === 0) return [];
    return step.x.map((xv, idx) => {
      const row = { x: xv };
      stepSeries.forEach((s) => {
        row[s.key] = Array.isArray(s.data) && s.data[idx] !== undefined ? s.data[idx] : null;
      });
      return row;
    });
  }, [step, stepSeries]);

  return (
    <div className="step-chart-wrapper">
      <ResponsiveContainer width="100%" height={height}>
        <LineChart data={chartData} margin={{ top: 10, right: 20, left: 4, bottom: 16 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="var(--card-border)" vertical={false} />
          <XAxis
            dataKey="x"
            stroke="var(--text-secondary)"
            tick={{ fill: 'var(--text-secondary)', fontWeight: 600, fontSize: 12 }}
            tickMargin={10}
            label={{
              value: xLabel || 'Time (s)',
              position: 'insideBottom',
              offset: -10,
              fill: 'var(--text-secondary)',
              fontSize: 12,
              fontWeight: 600,
            }}
          />
          <YAxis
            stroke="var(--text-secondary)"
            tick={{ fill: 'var(--text-secondary)', fontWeight: 600, fontSize: 12 }}
            tickMargin={8}
            width={48}
            domain={['auto', 'auto']}
          />
          <Tooltip
            contentStyle={{
              backgroundColor: 'var(--card-bg)',
              border: '1px solid var(--accent-primary)',
              borderRadius: '12px',
              color: 'var(--text-primary)',
              boxShadow: '0 8px 24px var(--shadow-color)',
            }}
            labelStyle={{ color: 'var(--text-secondary)', fontWeight: 600, marginBottom: '4px' }}
          />
          <Legend wrapperStyle={{ paddingTop: '14px', fontWeight: 600, color: 'var(--text-primary)' }} />

          {Array.isArray(step?.reference_lines) &&
            step.reference_lines.map((rl, idx) => (
              <ReferenceLine
                key={`rl-${idx}`}
                y={rl.y}
                stroke={rl.color || '#94a3b8'}
                strokeDasharray="4 4"
                label={{
                  value: rl.label,
                  position: 'insideTopRight',
                  fill: rl.color || 'var(--text-secondary)',
                  fontSize: 11,
                  fontWeight: 600,
                }}
              />
            ))}

          {stepSeries.map((s) => (
            <Line
              key={s.key}
              type={s.type || 'monotone'}
              dataKey={s.key}
              name={s.name}
              stroke={s.color}
              strokeWidth={s.dashed ? 2 : 2.5}
              strokeDasharray={s.dashed ? '6 5' : undefined}
              dot={false}
              isAnimationActive={false}
            />
          ))}
        </LineChart>
      </ResponsiveContainer>

      {step.constellation_data && step.constellation_data.length > 0 && (
        <div className="demod-constellation" key={stepKey}>
          <h5>Recovered I/Q Constellation</h5>
          <ResponsiveContainer width="100%" height={280}>
            <ScatterChart margin={{ top: 12, right: 20, bottom: 16, left: 12 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="var(--card-border)" />
              <XAxis
                type="number"
                dataKey="I"
                name="In-Phase (I)"
                domain={[-1.6, 1.6]}
                stroke="var(--text-secondary)"
                tick={{ fill: 'var(--text-secondary)', fontWeight: 600, fontSize: 12 }}
              />
              <YAxis
                type="number"
                dataKey="Q"
                name="Quadrature (Q)"
                domain={[-1.6, 1.6]}
                stroke="var(--text-secondary)"
                tick={{ fill: 'var(--text-secondary)', fontWeight: 600, fontSize: 12 }}
              />
              <Tooltip
                cursor={{ strokeDasharray: '3 3' }}
                contentStyle={{
                  backgroundColor: 'var(--card-bg)',
                  borderColor: 'var(--accent-primary)',
                  borderRadius: '8px',
                  color: 'var(--text-primary)',
                }}
              />
              <ReferenceLine y={0} stroke="var(--text-secondary)" opacity={0.45} />
              <ReferenceLine x={0} stroke="var(--text-secondary)" opacity={0.45} />
              <Scatter
                name="Received Symbols"
                data={step.constellation_data}
                fill="var(--accent-secondary)"
                isAnimationActive={false}
              />
            </ScatterChart>
          </ResponsiveContainer>
        </div>
      )}
    </div>
  );
};

const Demodulator = () => {
  const [searchParams, setSearchParams] = useSearchParams();
  const [schemes, setSchemes] = useState([]);
  const [selectedScheme, setSelectedScheme] = useState(() => searchParams.get('type') || 'am');
  const [paramsByScheme, setParamsByScheme] = useState({});
  const [seed, setSeed] = useState(42);
  const [result, setResult] = useState(null);
  const [activeStepIdx, setActiveStepIdx] = useState(0);
  const [viewMode, setViewMode] = useState('single'); // 'single' | 'cascade'
  const [isPlaying, setIsPlaying] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  // Transition & morph animation state
  const [transitionDir, setTransitionDir] = useState('forward');
  const [displayedStep, setDisplayedStep] = useState(null);
  const [isMorphing, setIsMorphing] = useState(false);

  const prevStepIdxRef = useRef(0);
  const prevSchemeRef = useRef(selectedScheme);
  const displayedStepRef = useRef(null);
  const rafRef = useRef(null);

  // Load supported demodulation schemes & parameter schemas
  useEffect(() => {
    demodApi
      .listSchemes()
      .then((data) => {
        if (Array.isArray(data?.schemes) && data.schemes.length > 0) {
          setSchemes(data.schemes);
          const defaults = {};
          data.schemes.forEach((scheme) => {
            const pObj = {};
            (Array.isArray(scheme.schema) ? scheme.schema : []).forEach((item) => {
              pObj[item.name] = item.default;
            });
            defaults[scheme.id] = pObj;
          });
          setParamsByScheme(defaults);

          const requested = searchParams.get('type');
          if (requested && data.schemes.some((s) => s.id === requested)) {
            setSelectedScheme(requested);
          } else if (!data.schemes.some((s) => s.id === selectedScheme)) {
            setSelectedScheme(data.schemes[0].id);
          }
        }
      })
      .catch(() => setError('Could not connect to backend demodulation service.'));
  }, []);

  const currentMeta = useMemo(
    () => schemes.find((s) => s.id === selectedScheme) || null,
    [schemes, selectedScheme]
  );

  const currentParams = useMemo(
    () => paramsByScheme[selectedScheme] || {},
    [paramsByScheme, selectedScheme]
  );

  const runSimulation = useCallback(async () => {
    if (!selectedScheme || !paramsByScheme[selectedScheme]) return;
    setLoading(true);
    setError(null);
    try {
      const data = await demodApi.run(selectedScheme, paramsByScheme[selectedScheme], seed);
      if (data.error) throw new Error(data.error);
      setResult({ ...data, _requestedId: selectedScheme });
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, [selectedScheme, paramsByScheme, seed]);

  useEffect(() => {
    const timer = setTimeout(() => {
      runSimulation();
    }, 220);
    return () => clearTimeout(timer);
  }, [runSimulation]);

  // Auto-play through demodulation steps
  useEffect(() => {
    if (!isPlaying || !result || !result.steps || result.steps.length === 0) return;
    const interval = setInterval(() => {
      setActiveStepIdx((prev) => {
        if (prev >= result.steps.length - 1) {
          setIsPlaying(false);
          return prev;
        }
        setTransitionDir('forward');
        return prev + 1;
      });
    }, AUTOPLAY_INTERVAL_MS);
    return () => clearInterval(interval);
  }, [isPlaying, result]);

  const steps = result?.steps || [];
  const activeStep = steps[activeStepIdx] || steps[0] || null;

  // Smooth waveform morphing when stepping between stages of the same scheme
  useEffect(() => {
    if (rafRef.current) {
      cancelAnimationFrame(rafRef.current);
      rafRef.current = null;
    }

    if (!activeStep) {
      setDisplayedStep(null);
      displayedStepRef.current = null;
      setIsMorphing(false);
      return;
    }

    const stepChanged = prevStepIdxRef.current !== activeStepIdx;
    const sameScheme =
      prevSchemeRef.current === selectedScheme &&
      (result?._requestedId || result?.scheme) === selectedScheme;
    const startStep = displayedStepRef.current;

    prevStepIdxRef.current = activeStepIdx;
    prevSchemeRef.current = selectedScheme;

    if (stepChanged && sameScheme && viewMode === 'single' && canMorphBetweenSteps(startStep, activeStep)) {
      setIsMorphing(true);
      const startTime = performance.now();

      const tick = (now) => {
        const elapsed = now - startTime;
        const progress = Math.min(1, elapsed / MORPH_DURATION_MS);
        const frameStep = progress >= 1 ? activeStep : interpolateStep(startStep, activeStep, progress);

        displayedStepRef.current = frameStep;
        setDisplayedStep(frameStep);

        if (progress < 1) {
          rafRef.current = requestAnimationFrame(tick);
        } else {
          setIsMorphing(false);
          rafRef.current = null;
        }
      };

      rafRef.current = requestAnimationFrame(tick);
    } else {
      setIsMorphing(false);
      displayedStepRef.current = activeStep;
      setDisplayedStep(activeStep);
    }

    return () => {
      if (rafRef.current) {
        cancelAnimationFrame(rafRef.current);
        rafRef.current = null;
      }
    };
  }, [activeStep, activeStepIdx, selectedScheme, viewMode, result?._requestedId, result?.scheme]);

  const goToStep = (nextIdx) => {
    if (nextIdx === activeStepIdx) return;
    setTransitionDir(nextIdx > activeStepIdx ? 'forward' : 'backward');
    setIsPlaying(false);
    setViewMode('single');
    setActiveStepIdx(nextIdx);
  };

  const handleSelectScheme = (schemeId) => {
    setIsPlaying(false);
    setTransitionDir('forward');
    setActiveStepIdx(0);
    setSelectedScheme(schemeId);
    setSearchParams({ type: schemeId });
  };

  const handleParamChange = (e) => {
    const { name, value } = e.target;
    setParamsByScheme((prev) => ({
      ...prev,
      [selectedScheme]: {
        ...(prev[selectedScheme] || {}),
        [name]: parseFloat(value),
      },
    }));
  };

  const handlePlayToggle = () => {
    if (!result || !result.steps) return;
    if (!isPlaying && activeStepIdx >= result.steps.length - 1) {
      setTransitionDir('forward');
      setActiveStepIdx(0);
    }
    setViewMode('single');
    setIsPlaying((prev) => !prev);
  };

  const nameCounts = useMemo(() => {
    const counts = {};
    schemes.forEach((s) => {
      counts[s.name] = (counts[s.name] || 0) + 1;
    });
    return counts;
  }, [schemes]);

  const coreSchemes = useMemo(() => schemes.filter((s) => CORE_DEMOD_IDS.has(s.id)), [schemes]);
  const customSchemes = useMemo(() => schemes.filter((s) => !CORE_DEMOD_IDS.has(s.id)), [schemes]);

  const formatTabLabel = (scheme) =>
    nameCounts[scheme.name] > 1 && !CORE_DEMOD_IDS.has(scheme.id)
      ? `${scheme.name} (${scheme.id})`
      : scheme.name;

  const renderedStep = displayedStep || activeStep;
  const progressPercent = steps.length > 1 ? (activeStepIdx / (steps.length - 1)) * 100 : 0;

  return (
    <div className="page-shell">
      <div className="page-header glass-panel">
        <div className="page-header-top">
          <div className="page-header-copy">
            <span className="eyebrow-badge">
              <GitBranch size={13} /> Receiver Pipeline Lab
            </span>
            <h2>
              <GitBranch className="inline-icon" /> Step-by-Step Demodulation Lab
            </h2>
            <p className="page-subtitle">
              Inspect how any modulated signal transforms across every receiver stage — from AWGN channel to recovered message.
            </p>
          </div>
        </div>

        <div className="tabs" role="tablist" aria-label="Demodulation schemes">
          {coreSchemes.map((scheme) => (
            <button
              key={scheme.id}
              className={`tab-btn ${selectedScheme === scheme.id ? 'active' : ''}`}
              onClick={() => handleSelectScheme(scheme.id)}
            >
              {formatTabLabel(scheme)}
            </button>
          ))}
          {coreSchemes.length > 0 && customSchemes.length > 0 && (
            <span className="tabs-separator" aria-hidden="true" />
          )}
          {customSchemes.map((scheme) => (
            <button
              key={scheme.id}
              className={`tab-btn tab-btn-custom ${selectedScheme === scheme.id ? 'active' : ''}`}
              onClick={() => handleSelectScheme(scheme.id)}
            >
              {formatTabLabel(scheme)}
            </button>
          ))}
        </div>
      </div>

      {/* Receiver Block Pipeline Bar */}
      {steps.length > 0 && (
        <div className="pipeline-panel glass-panel">
          <div className="pipeline-header">
            <div>
              <span className="scheme-badge">{currentMeta?.category || 'Signal'}</span>
              <h3 className="pipeline-title">{currentMeta?.full_name || selectedScheme.toUpperCase()}</h3>
              <p className="pipeline-desc">{currentMeta?.description}</p>
            </div>

            <div className="pipeline-toolbar">
              <div className="view-toggle">
                <button
                  className={`view-btn ${viewMode === 'single' ? 'active' : ''}`}
                  onClick={() => setViewMode('single')}
                >
                  <Focus size={15} /> Step View
                </button>
                <button
                  className={`view-btn ${viewMode === 'cascade' ? 'active' : ''}`}
                  onClick={() => {
                    setIsPlaying(false);
                    setViewMode('cascade');
                  }}
                >
                  <Layers size={15} /> All Steps
                </button>
              </div>

              <button className={`btn btn-primary btn-sm ${isPlaying ? 'playing-btn' : ''}`} onClick={handlePlayToggle}>
                {isPlaying ? <Pause size={15} /> : <Play size={15} />}
                {isPlaying ? 'Pause' : 'Play Steps'}
              </button>
            </div>
          </div>

          <div className="pipeline-blocks">
            {steps.map((step, idx) => {
              const isPassed = viewMode === 'single' && idx < activeStepIdx;
              const isActive = viewMode === 'single' && idx === activeStepIdx;
              const isArrowActive = viewMode === 'single' && idx < activeStepIdx;
              return (
                <React.Fragment key={step.id}>
                  <button
                    className={`pipeline-block ${isActive ? 'active' : ''} ${isPassed ? 'passed' : ''}`}
                    onClick={() => goToStep(idx)}
                  >
                    <span className="block-num">Step {step.step_number}</span>
                    <span className="block-name">{step.block_label}</span>
                    {isActive && isPlaying && <span className="autoplay-bar" key={`ap-${activeStepIdx}`} />}
                  </button>
                  {idx < steps.length - 1 && (
                    <span className={`pipeline-arrow-wrap ${isArrowActive ? 'flow-active' : ''} ${isPlaying && idx === activeStepIdx ? 'flow-pulse' : ''}`}>
                      <ArrowRight className="pipeline-arrow" size={18} />
                    </span>
                  )}
                </React.Fragment>
              );
            })}
          </div>

          {viewMode === 'single' && (
            <div className="pipeline-progress-track" aria-hidden="true">
              <div className="pipeline-progress-fill" style={{ width: `${progressPercent}%` }} />
            </div>
          )}
        </div>
      )}

      <div className="workbench-grid">
        {/* Controls Sidebar */}
        <div className="controls-panel glass-panel demod-controls">
          <div className="controls-header-row">
            <h3 className="controls-title" style={{ borderBottom: 'none', paddingBottom: 0 }}>
              <Settings2 size={18} /> Parameters
            </h3>
            {result && result.category !== 'Analog' && (
              <button
                className="btn btn-outline btn-xs"
                onClick={() => setSeed((s) => s + 1)}
                title="Generate a fresh random bit/symbol sequence"
              >
                <RefreshCw size={13} /> New Bits
              </button>
            )}
          </div>
          <div className="controls-divider" />

          {Array.isArray(currentMeta?.schema) &&
            currentMeta.schema.map((p) => {
              const val = currentParams[p.name] !== undefined ? currentParams[p.name] : p.default;
              return (
                <div className="control-group" key={p.name}>
                  <label>
                    <span>{p.label}</span>
                    <span className="control-value">{val}</span>
                  </label>
                  <input
                    type="range"
                    name={p.name}
                    min={p.min}
                    max={p.max}
                    step={p.step || 1}
                    value={val}
                    onChange={handleParamChange}
                  />
                </div>
              );
            })}

          {Array.isArray(result?.metrics) && result.metrics.length > 0 && (
            <div className="metrics-box">
              <h4>Demodulation Performance</h4>
              <div className="metrics-grid">
                {result.metrics.map((m, i) => (
                  <div key={i} className={`metric-card status-${m.status || 'neutral'}`}>
                    <span className="metric-label">{m.label}</span>
                    <span className="metric-value">{m.value}</span>
                  </div>
                ))}
              </div>
            </div>
          )}

          {loading && (
            <div className="loading-state">
              <Loader2 className="spinner" /> Simulating Receiver...
            </div>
          )}
          {error && <div className="error-state">{error}</div>}
        </div>

        {/* Visualization Stage */}
        <div className="stage-panel glass-panel demod-stage">
          {viewMode === 'single' && renderedStep ? (
            <div className="single-step-view">
              <div
                key={`hdr-${selectedScheme}-${activeStep.id}`}
                className={`step-detail-header step-enter-${transitionDir}`}
              >
                <div>
                  <span className="step-pill">
                    Stage {activeStep.step_number} of {steps.length}
                    {isMorphing && <span className="morph-indicator"> • Transitioning</span>}
                  </span>
                  <h3 className="step-heading">{activeStep.title}</h3>
                  <p className="step-explanation">{activeStep.description}</p>
                </div>
                <div className="equation-badge">{activeStep.equation}</div>
              </div>

              <div className={`chart-transition-frame ${isMorphing ? 'morphing' : ''}`}>
                <StepChart
                  step={renderedStep}
                  xLabel={result?.x_label}
                  height={420}
                  stepKey={`${selectedScheme}-${activeStep.id}`}
                />
              </div>

              <div className="step-nav-footer">
                <button
                  className="btn btn-outline"
                  disabled={activeStepIdx === 0}
                  onClick={() => goToStep(Math.max(0, activeStepIdx - 1))}
                >
                  <ChevronLeft size={16} /> Previous Step
                </button>
                <span className="step-counter">
                  Step {activeStep.step_number} / {steps.length}
                </span>
                <button
                  className="btn btn-primary"
                  disabled={activeStepIdx >= steps.length - 1}
                  onClick={() => goToStep(Math.min(steps.length - 1, activeStepIdx + 1))}
                >
                  Next Step <ChevronRight size={16} />
                </button>
              </div>
            </div>
          ) : viewMode === 'cascade' && steps.length > 0 ? (
            <div className="cascade-view">
              {steps.map((step, idx) => (
                <div
                  key={`${selectedScheme}-${step.id}`}
                  className="cascade-step-card"
                  style={{ animationDelay: `${idx * 75}ms` }}
                >
                  <div className="step-detail-header compact">
                    <div>
                      <span className="step-pill">Step {step.step_number}</span>
                      <h4 className="step-heading">{step.title}</h4>
                      <p className="step-explanation">{step.description}</p>
                    </div>
                    <div className="equation-badge">{step.equation}</div>
                  </div>
                  <StepChart step={step} xLabel={result?.x_label} height={270} stepKey={`${selectedScheme}-${step.id}`} />
                </div>
              ))}
            </div>
          ) : (
            <div className="empty-chart" style={{ color: 'var(--text-secondary)', fontWeight: 600 }}>
              Select a modulation scheme to simulate its demodulation pipeline.
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default Demodulator;
