import React, { useState, useEffect, useCallback } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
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
import { Activity, Settings2, Loader2, GitBranch, Radio } from 'lucide-react';
import { signalsApi } from '../api/client';
import './SignalVisualizer.css';

const STANDARD_TABS = [
  { id: 'am', label: 'AM' },
  { id: 'fm', label: 'FM' },
  { id: 'pm', label: 'PM' },
];

const SignalVisualizer = () => {
  const [searchParams, setSearchParams] = useSearchParams();
  const [signalType, setSignalType] = useState(() => searchParams.get('tab') || 'am');
  const [data, setData] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [constellationData, setConstellationData] = useState(null);
  const [pulseShapeData, setPulseShapeData] = useState(null);
  const [eyeDiagramData, setEyeDiagramData] = useState(null);
  const [berCurves, setBerCurves] = useState(null);

  const [customTabs, setCustomTabs] = useState([]);
  const [schemaParams, setSchemaParams] = useState([]);
  const [schemaReadyFor, setSchemaReadyFor] = useState(() =>
    (searchParams.get('tab') || 'am').startsWith('custom_') ? null : (searchParams.get('tab') || 'am')
  );
  const [params, setParams] = useState({
    carrier_freq: 15,
    message_freq: 2,
    modulation_index: 1.5,
    duration: 1.0,
    sample_rate: 1000,
  });

  useEffect(() => {
    signalsApi
      .list()
      .then((resData) => {
        if (Array.isArray(resData?.custom)) {
          setCustomTabs(resData.custom);
        }
      })
      .catch((err) => console.error('Failed to load scripts list', err));
  }, []);

  useEffect(() => {
    let cancelled = false;
    if (signalType.startsWith('custom_')) {
      const scriptName = signalType.replace('custom_', '');
      setSchemaReadyFor(null);
      setSchemaParams([]);
      signalsApi
        .getCustomSchema(scriptName)
        .then((resData) => {
          if (cancelled) return;
          const schemaList = Array.isArray(resData?.schema) ? resData.schema : [];
          if (schemaList.length > 0) {
            setSchemaParams(schemaList);
            setParams((prev) => {
              const newParams = { ...prev };
              schemaList.forEach((p) => {
                if (newParams[p.name] === undefined) {
                  newParams[p.name] = p.default;
                }
              });
              return newParams;
            });
            setSchemaReadyFor(signalType);
          } else {
            setSchemaParams([]);
            if (resData?.error) {
              setError(resData.error);
            } else {
              setSchemaReadyFor(signalType);
            }
          }
        })
        .catch((err) => {
          if (cancelled) return;
          console.error('Schema fetch error', err);
          setError('Failed to fetch simulation schema.');
        });
    } else {
      setSchemaParams([]);
      setSchemaReadyFor(signalType);
    }
    return () => {
      cancelled = true;
    };
  }, [signalType]);

  const fetchSignal = useCallback(async () => {
    if (signalType.startsWith('custom_') && schemaReadyFor !== signalType) {
      return;
    }
    setLoading(true);
    setError(null);

    try {
      const result = signalType.startsWith('custom_')
        ? await signalsApi.runCustom(signalType.replace('custom_', ''), params)
        : await signalsApi.runStandard(signalType, params);
      if (result?.error) throw new Error(result.error);

      const hasTime = Array.isArray(result?.time);
      const hasConstellation = Array.isArray(result?.constellation_data) && result.constellation_data.length > 0;
      const hasPulse = Boolean(
        result?.pulse_shape_data &&
          Array.isArray(result.pulse_shape_data.time) &&
          Array.isArray(result.pulse_shape_data.amplitude)
      );
      const hasEye = Boolean(
        result?.eye_diagram_data &&
          Array.isArray(result.eye_diagram_data.traces) &&
          Array.isArray(result.eye_diagram_data.eye_time)
      );
      const hasBer = Boolean(
        result?.ber_curves &&
          Array.isArray(result.ber_curves.curves) &&
          Array.isArray(result.ber_curves.snr_db)
      );

      if (!hasTime && !hasConstellation && !hasPulse && !hasEye && !hasBer) {
        if (Array.isArray(result?.steps)) {
          throw new Error(
            'This script returned demodulation "steps" data instead of modulation waveforms. Please publish it under Demodulation Scripts.'
          );
        }
        throw new Error('Simulation script did not return a valid "time" array or chart data.');
      }

      const formattedData = hasTime
        ? result.time.map((t, i) => {
            const sig = Array.isArray(result.signal)
              ? result.signal[i]
              : Array.isArray(result.am_signal)
              ? result.am_signal[i]
              : Array.isArray(result.fm_signal)
              ? result.fm_signal[i]
              : 0;
            return {
              time: typeof t === 'number' ? t.toFixed(3) : t ?? 0,
              Signal: sig !== undefined && sig !== null && !isNaN(sig) ? sig : null,
              Carrier:
                Array.isArray(result.carrier) && result.carrier[i] !== undefined && !isNaN(result.carrier[i])
                  ? result.carrier[i]
                  : null,
              Message:
                Array.isArray(result.message) && result.message[i] !== undefined
                  ? result.message[i]
                  : Array.isArray(result.Message) && result.Message[i] !== undefined
                  ? result.Message[i]
                  : null,
              I_channel:
                Array.isArray(result.I_channel) && result.I_channel[i] !== undefined && !isNaN(result.I_channel[i])
                  ? result.I_channel[i]
                  : null,
              Q_channel:
                Array.isArray(result.Q_channel) && result.Q_channel[i] !== undefined && !isNaN(result.Q_channel[i])
                  ? result.Q_channel[i]
                  : null,
            };
          })
        : [];
      setData(formattedData);

      setConstellationData(hasConstellation ? result.constellation_data : null);
      setPulseShapeData(hasPulse ? result.pulse_shape_data : null);
      setEyeDiagramData(hasEye ? result.eye_diagram_data : null);
      setBerCurves(hasBer ? result.ber_curves : null);
    } catch (err) {
      setData([]);
      setConstellationData(null);
      setPulseShapeData(null);
      setEyeDiagramData(null);
      setBerCurves(null);
      setError(
        err.message.includes('Unexpected token')
          ? 'Python Simulation yielded non-standard data types.'
          : err.message
      );
    } finally {
      setLoading(false);
    }
  }, [signalType, params, schemaReadyFor]);

  useEffect(() => {
    const timeoutId = setTimeout(() => {
      fetchSignal();
    }, 280);
    return () => clearTimeout(timeoutId);
  }, [fetchSignal]);

  const handleSelectTab = (tabId) => {
    setError(null);
    setSignalType(tabId);
    setSearchParams({ tab: tabId });
  };

  const handleParamChange = (e) => {
    const { name, value } = e.target;
    setParams((prev) => ({ ...prev, [name]: parseFloat(value) }));
  };

  const getDemodLink = () => {
    if (['am', 'fm', 'pm'].includes(signalType)) return `/demodulator?type=${signalType}`;
    const lower = signalType.toLowerCase();
    if (lower.includes('ask')) return '/demodulator?type=ask';
    if (lower.includes('bpsk')) return '/demodulator?type=bpsk';
    if (lower.includes('fsk')) return '/demodulator?type=fsk';
    if (lower.includes('qpsk')) return '/demodulator?type=qpsk';
    if (lower.includes('qam16')) return '/demodulator?type=qam16';
    if (lower.includes('pam')) return '/demodulator?type=pam';
    if (lower.includes('testsim') || lower.includes('ofdm')) return '/demodulator?type=ofdm';
    return '/demodulator';
  };

  const activeLabel = signalType.startsWith('custom_')
    ? signalType.replace('custom_', '').replace(/_/g, ' ')
    : signalType.toUpperCase();

  return (
    <div className="page-shell">
      <div className="page-header glass-panel">
        <div className="page-header-top">
          <div className="page-header-copy">
            <span className="eyebrow-badge">
              <Radio size={13} /> Modulation &amp; Channel Lab
            </span>
            <h2>
              <Activity className="inline-icon" /> Signal Visualizer
            </h2>
            <p className="page-subtitle">
              Adjust carrier, message, and channel parameters in real time to inspect waveforms, constellations, eye diagrams, and BER curves.
            </p>
          </div>
          <Link to={getDemodLink()} className="btn btn-outline btn-sm">
            <GitBranch size={16} /> Simulate Demodulation
          </Link>
        </div>

        <div className="tabs-grouped">
          <div className="tabs" role="tablist" aria-label="Simulation schemes">
            {STANDARD_TABS.map((t) => (
              <button
                key={t.id}
                className={`tab-btn ${signalType === t.id ? 'active' : ''}`}
                onClick={() => handleSelectTab(t.id)}
              >
                {t.label}
              </button>
            ))}
            {customTabs.length > 0 && <span className="tabs-separator" aria-hidden="true" />}
            {customTabs.map((tab) => {
              const fullId = `custom_${tab}`;
              return (
                <button
                  key={fullId}
                  className={`tab-btn tab-btn-custom ${signalType === fullId ? 'active' : ''}`}
                  onClick={() => handleSelectTab(fullId)}
                >
                  {tab.replace(/_/g, ' ')}
                </button>
              );
            })}
          </div>
        </div>
      </div>

      <div className="workbench-grid">
        <div className="controls-panel glass-panel">
          <div className="controls-header-meta">
            <h3 className="controls-title" style={{ borderBottom: 'none', paddingBottom: 0 }}>
              <Settings2 size={18} /> Parameters
            </h3>
            <span className="chart-section-tag">{activeLabel}</span>
          </div>
          <div className="controls-divider" />

          {schemaParams.length > 0 ? (
            schemaParams.map((p) => {
              const val = params[p.name] !== undefined ? params[p.name] : p.default;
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
            })
          ) : (
            <>
              <div className="control-group">
                <label>
                  <span>Carrier Freq.</span>
                  <span className="control-value">{params.carrier_freq || 15} Hz</span>
                </label>
                <input
                  type="range"
                  name="carrier_freq"
                  min="5"
                  max="100"
                  step="1"
                  value={params.carrier_freq || 15}
                  onChange={handleParamChange}
                />
              </div>

              <div className="control-group">
                <label>
                  <span>Message Freq.</span>
                  <span className="control-value">{params.message_freq || 2} Hz</span>
                </label>
                <input
                  type="range"
                  name="message_freq"
                  min="0.5"
                  max="20"
                  step="0.5"
                  value={params.message_freq || 2}
                  onChange={handleParamChange}
                />
              </div>

              <div className="control-group">
                <label>
                  <span>Modulation Index</span>
                  <span className="control-value">{params.modulation_index || 1.5}</span>
                </label>
                <input
                  type="range"
                  name="modulation_index"
                  min="0"
                  max="10"
                  step="0.1"
                  value={params.modulation_index || 1.5}
                  onChange={handleParamChange}
                />
              </div>
            </>
          )}

          {loading && (
            <div className="loading-state">
              <Loader2 size={16} className="spinner" /> Generating Data...
            </div>
          )}
          {error && <div className="error-state">{error}</div>}
        </div>

        <div className="stage-panel glass-panel">
          {data.length > 0 || constellationData || pulseShapeData || eyeDiagramData || berCurves ? (
            <>
              {data.length > 0 && (
                <div className="chart-section">
                  <div className="chart-section-header">
                    <h4>Time-Domain Waveform</h4>
                    <span className="chart-section-tag">{activeLabel}</span>
                  </div>
                  <ResponsiveContainer width="100%" height={400}>
                    <LineChart data={data} margin={{ top: 8, right: 16, left: 4, bottom: 8 }}>
                      <CartesianGrid strokeDasharray="3 3" stroke="var(--card-border)" vertical={false} />
                      <XAxis
                        dataKey="time"
                        stroke="var(--text-secondary)"
                        tick={{ fill: 'var(--text-secondary)', fontWeight: 600, fontSize: 12 }}
                        tickMargin={10}
                      />
                      <YAxis
                        stroke="var(--text-secondary)"
                        tick={{ fill: 'var(--text-secondary)', fontWeight: 600, fontSize: 12 }}
                        tickMargin={8}
                        width={46}
                      />
                      <Tooltip
                        contentStyle={{
                          backgroundColor: 'var(--card-bg)',
                          border: '1px solid var(--accent-primary)',
                          borderRadius: '12px',
                          color: 'var(--text-primary)',
                          boxShadow: '0 8px 24px var(--shadow-color)',
                        }}
                        itemStyle={{ fontWeight: 600 }}
                        labelStyle={{ color: 'var(--text-secondary)', fontWeight: 600, marginBottom: '4px' }}
                      />
                      <Legend wrapperStyle={{ paddingTop: '14px', fontWeight: 600, color: 'var(--text-primary)' }} />
                      <Line type="monotone" dataKey="Signal" stroke="var(--accent-primary)" dot={false} strokeWidth={2.5} isAnimationActive={false} />
                      {data[0] && data[0].Message !== null && (
                        <Line type="step" dataKey="Message" stroke="var(--accent-secondary)" dot={false} strokeWidth={2} strokeDasharray="6 6" opacity={0.85} isAnimationActive={false} />
                      )}
                      {data[0] && data[0].I_channel !== null && (
                        <Line type="step" dataKey="I_channel" stroke="#8b5cf6" dot={false} strokeWidth={2} opacity={0.75} isAnimationActive={false} />
                      )}
                      {data[0] && data[0].Q_channel !== null && (
                        <Line type="step" dataKey="Q_channel" stroke="#f43f5e" dot={false} strokeWidth={2} opacity={0.75} isAnimationActive={false} />
                      )}
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              )}

              {constellationData && (
                <div className="chart-section">
                  <div className="chart-section-header">
                    <h4>I/Q Constellation Scatter</h4>
                    <span className="chart-section-tag">{constellationData.length} Symbols</span>
                  </div>
                  <ResponsiveContainer width="100%" height={330}>
                    <ScatterChart margin={{ top: 16, right: 20, bottom: 16, left: 16 }}>
                      <CartesianGrid strokeDasharray="3 3" stroke="var(--card-border)" />
                      <XAxis type="number" dataKey="I" name="In-Phase" domain={[-2, 2]} stroke="var(--text-secondary)" tick={{ fill: 'var(--text-secondary)', fontWeight: 600, fontSize: 12 }} />
                      <YAxis type="number" dataKey="Q" name="Quadrature" domain={[-2, 2]} stroke="var(--text-secondary)" tick={{ fill: 'var(--text-secondary)', fontWeight: 600, fontSize: 12 }} />
                      <Tooltip cursor={{ strokeDasharray: '3 3' }} contentStyle={{ backgroundColor: 'var(--card-bg)', borderColor: 'var(--accent-primary)', borderRadius: '8px', color: 'var(--text-primary)' }} />
                      <ReferenceLine y={0} stroke="var(--text-secondary)" opacity={0.5} />
                      <ReferenceLine x={0} stroke="var(--text-secondary)" opacity={0.5} />
                      <Scatter name="Symbols" data={constellationData} fill="var(--accent-secondary)" isAnimationActive={false} />
                    </ScatterChart>
                  </ResponsiveContainer>
                </div>
              )}

              {pulseShapeData && Array.isArray(pulseShapeData.time) && Array.isArray(pulseShapeData.amplitude) && (
                <div className="chart-section">
                  <div className="chart-section-header">
                    <h4>Raised Cosine Pulse Shape</h4>
                    <span className="chart-section-tag">Impulse Response</span>
                  </div>
                  <ResponsiveContainer width="100%" height={280}>
                    <LineChart data={pulseShapeData.time.map((t, i) => ({ time: t, amplitude: pulseShapeData.amplitude[i] }))}>
                      <CartesianGrid strokeDasharray="3 3" stroke="var(--card-border)" vertical={false} />
                      <XAxis type="number" dataKey="time" stroke="var(--text-secondary)" tick={{ fill: 'var(--text-secondary)', fontWeight: 600, fontSize: 12 }} />
                      <YAxis stroke="var(--text-secondary)" tick={{ fill: 'var(--text-secondary)', fontWeight: 600, fontSize: 12 }} />
                      <Tooltip contentStyle={{ backgroundColor: 'var(--card-bg)', border: '1px solid var(--accent-primary)', borderRadius: '12px', color: 'var(--text-primary)' }} />
                      <Line type="monotone" dataKey="amplitude" stroke="#8b5cf6" strokeWidth={2.5} dot={false} isAnimationActive={false} />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              )}

              {eyeDiagramData && Array.isArray(eyeDiagramData.traces) && Array.isArray(eyeDiagramData.eye_time) && (
                <div className="chart-section">
                  <div className="chart-section-header">
                    <h4>Eye Diagram</h4>
                    <span className="chart-section-tag">{eyeDiagramData.traces.length} Overlaid Traces</span>
                  </div>
                  <ResponsiveContainer width="100%" height={360}>
                    <LineChart>
                      <CartesianGrid strokeDasharray="3 3" stroke="var(--card-border)" vertical={false} />
                      <XAxis type="number" dataKey="time" domain={['dataMin', 'dataMax']} stroke="var(--text-secondary)" tick={{ fill: 'var(--text-secondary)', fontWeight: 600, fontSize: 12 }} tickMargin={10} />
                      <YAxis stroke="var(--text-secondary)" tick={{ fill: 'var(--text-secondary)', fontWeight: 600, fontSize: 12 }} tickMargin={8} width={45} domain={['auto', 'auto']} />
                      {eyeDiagramData.traces.map((trace, idx) => (
                        <Line
                          key={idx}
                          data={Array.isArray(trace) ? trace.map((amp, i) => ({ time: eyeDiagramData.eye_time[i], amp })) : []}
                          type="monotone"
                          dataKey="amp"
                          stroke="var(--accent-primary)"
                          strokeWidth={1.2}
                          dot={false}
                          opacity={0.32}
                          isAnimationActive={false}
                        />
                      ))}
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              )}

              {berCurves && Array.isArray(berCurves.curves) && Array.isArray(berCurves.snr_db) && (
                <div className="chart-section">
                  <div className="chart-section-header">
                    <h4>Bit Error Rate (BER) vs SNR</h4>
                    <span className="chart-section-tag">Log Scale</span>
                  </div>
                  <ResponsiveContainer width="100%" height={420}>
                    <LineChart>
                      <CartesianGrid strokeDasharray="3 3" stroke="var(--card-border)" />
                      <XAxis type="number" dataKey="snr" domain={['dataMin', 'dataMax']} stroke="var(--text-secondary)" tick={{ fill: 'var(--text-secondary)', fontWeight: 600, fontSize: 12 }} label={{ value: 'SNR (dB)', position: 'insideBottom', offset: -5 }} />
                      <YAxis scale="log" domain={['auto', 'auto']} stroke="var(--text-secondary)" tick={{ fill: 'var(--text-secondary)', fontWeight: 600, fontSize: 12 }} label={{ value: 'BER', angle: -90, position: 'insideLeft' }} />
                      <Tooltip contentStyle={{ backgroundColor: 'var(--card-bg)', borderColor: 'var(--accent-primary)', borderRadius: '8px', color: 'var(--text-primary)' }} />
                      <Legend wrapperStyle={{ paddingTop: '14px', fontWeight: 600, color: 'var(--text-primary)' }} />
                      {berCurves.curves.map((curve, idx) => (
                        <Line
                          key={idx}
                          data={Array.isArray(curve?.data) ? curve.data.map((y, i) => ({ snr: berCurves.snr_db[i], val: y })) : []}
                          type="monotone"
                          dataKey="val"
                          name={curve.name}
                          stroke={curve.color}
                          strokeWidth={2}
                          strokeDasharray={curve.dashed ? '5 5' : ''}
                          dot={false}
                          isAnimationActive={false}
                        />
                      ))}
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              )}
            </>
          ) : (
            <div className="empty-chart">Adjust parameters to initialize signal simulation.</div>
          )}
        </div>
      </div>
    </div>
  );
};

export default SignalVisualizer;
