import React, { useState, useEffect, useCallback } from 'react';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer, ScatterChart, Scatter, ReferenceLine } from 'recharts';
import { Activity, Settings2, Loader2 } from 'lucide-react';
import './SignalVisualizer.css';

const SignalVisualizer = () => {
  const [signalType, setSignalType] = useState('am');
  const [data, setData] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [constellationData, setConstellationData] = useState(null);

  const [customTabs, setCustomTabs] = useState([]);
  const [schemaParams, setSchemaParams] = useState([]);
  const [params, setParams] = useState({
    carrier_freq: 15,
    message_freq: 2,
    modulation_index: 1.5,
    duration: 1.0,
    sample_rate: 1000
  });

  useEffect(() => {
    fetch('http://localhost:8000/api/signals/list')
      .then(res => res.json())
      .then(data => {
        if (data.custom) {
          setCustomTabs(data.custom);
        }
      }).catch(err => console.error("Failed to load scripts list", err));
  }, []);

  useEffect(() => {
    if (signalType.startsWith('custom_')) {
      const scriptName = signalType.replace('custom_', '');
      fetch(`http://localhost:8000/api/signals/custom/${scriptName}/schema`)
        .then(res => res.json())
        .then(data => {
          if (data.schema && data.schema.length > 0) {
            setSchemaParams(data.schema);
            setParams(prev => {
              const newParams = { ...prev };
              data.schema.forEach(p => {
                if (newParams[p.name] === undefined) {
                  newParams[p.name] = p.default;
                }
              });
              return newParams;
            });
          } else {
             setSchemaParams([]);
             if (data.error) setError(data.error);
          }
        }).catch(err => console.error("Schema fetch error", err));
    } else {
      setSchemaParams([]);
    }
  }, [signalType]);

  const fetchSignal = useCallback(async () => {
    if (signalType.startsWith('custom_') && schemaParams.length === 0 && !error) {
       // Avoid prematurely fetching custom signal if schema hasn't loaded yet
       return;
    }
    setLoading(true);
    setError(null);
    
    let url = `http://localhost:8000/api/signals/${signalType}`;
    if (signalType.startsWith('custom_')) {
      const scriptName = signalType.replace('custom_', '');
      url = `http://localhost:8000/api/signals/custom/${scriptName}`;
    }

    try {
      const response = await fetch(url, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(params)
      });
      if (!response.ok) throw new Error('Failed to fetch data');
      const result = await response.json();
      if (result.error) throw new Error(result.error);
      
        const formattedData = result.time.map((t, i) => {
        const sig = result.signal ? result.signal[i] : (result.am_signal || result.fm_signal || 0);
        return {
          time: t !== null && t !== undefined ? t.toFixed(3) : 0,
          Signal: (sig !== undefined && sig !== null && !isNaN(sig)) ? sig : null,
          Carrier: (result.carrier && result.carrier[i] !== undefined && !isNaN(result.carrier[i])) ? result.carrier[i] : null,
          Message: (result.message && result.message[i] !== undefined) ? result.message[i] : ((result.Message && result.Message[i] !== undefined) ? result.Message[i] : null),
          I_channel: (result.I_channel && result.I_channel[i] !== undefined && !isNaN(result.I_channel[i])) ? result.I_channel[i] : null,
          Q_channel: (result.Q_channel && result.Q_channel[i] !== undefined && !isNaN(result.Q_channel[i])) ? result.Q_channel[i] : null
        };
      });
      setData(formattedData);
      
      if (result.constellation_data) {
        setConstellationData(result.constellation_data);
      } else {
        setConstellationData(null);
      }
    } catch (err) {
      setError(err.message.includes("Unexpected token") ? "Python Simulation yielded non-standard data types." : err.message);
    } finally {
      setLoading(false);
    }
  }, [signalType, params, schemaParams.length, error]);

  useEffect(() => {
    const timeoutId = setTimeout(() => {
      fetchSignal();
    }, 300);
    return () => clearTimeout(timeoutId);
  }, [fetchSignal]);

  const handleParamChange = (e) => {
    const { name, value } = e.target;
    setParams(prev => ({ ...prev, [name]: parseFloat(value) }));
  };

  return (
    <div className="visualizer-container">
      <div className="header-glass glass-panel text-center">
        <h2><Activity className="inline-icon" /> Signal Visualizer</h2>
        <div className="tabs">
          <button className={`tab-btn ${signalType === 'am' ? 'active' : ''}`} onClick={() => setSignalType('am')}>AM</button>
          <button className={`tab-btn ${signalType === 'fm' ? 'active' : ''}`} onClick={() => setSignalType('fm')}>FM</button>
          <button className={`tab-btn ${signalType === 'pm' ? 'active' : ''}`} onClick={() => setSignalType('pm')}>PM</button>
          {customTabs.map(tab => (
            <button key={`custom_${tab}`} className={`tab-btn ${signalType === `custom_${tab}` ? 'active' : ''}`} onClick={() => setSignalType(`custom_${tab}`)} style={{color: signalType===`custom_${tab}`?'white':'var(--success)'}}>
              {tab.replace(/_/g, ' ')}
            </button>
          ))}
        </div>
      </div>

      <div className="visualizer-grid">
        <div className="controls-panel glass-panel">
          <h3 className="controls-title"><Settings2 size={18} /> Parameters</h3>
          
          {schemaParams.length > 0 ? (
            schemaParams.map(p => (
              <div className="control-group" key={p.name}>
                <label>{p.label} ({params[p.name] !== undefined ? params[p.name] : p.default})</label>
                <input 
                  type="range" 
                  name={p.name} 
                  min={p.min} 
                  max={p.max} 
                  step={p.step || 1} 
                  value={params[p.name] !== undefined ? params[p.name] : p.default} 
                  onChange={handleParamChange} 
                />
              </div>
            ))
          ) : (
            <>
              <div className="control-group">
                <label>Carrier Freq. ({params.carrier_freq || 15} Hz)</label>
                <input type="range" name="carrier_freq" min="5" max="100" step="1" value={params.carrier_freq || 15} onChange={handleParamChange} />
              </div>

              <div className="control-group">
                <label>Message Freq. ({params.message_freq || 2} Hz)</label>
                <input type="range" name="message_freq" min="0.5" max="20" step="0.5" value={params.message_freq || 2} onChange={handleParamChange} />
              </div>

              <div className="control-group">
                <label>Modulation Index ({params.modulation_index || 1.5})</label>
                <input type="range" name="modulation_index" min="0" max="10" step="0.1" value={params.modulation_index || 1.5} onChange={handleParamChange} />
              </div>
            </>
          )}
          
          {loading && <div className="loading-state"><Loader2 className="spinner" /> Generating Data...</div>}
          {error && <div className="error-state">{error}</div>}
        </div>

        <div className="chart-panel glass-panel" style={{flexDirection: "column", gap: "24px"}}>
          {data.length > 0 ? (
            <>
              <ResponsiveContainer width="100%" height={450}>
                <LineChart data={data}>
                  <CartesianGrid strokeDasharray="3 3" stroke="var(--card-border)" vertical={false} />
                  <XAxis dataKey="time" stroke="var(--text-secondary)" tick={{fill: 'var(--text-secondary)', fontWeight: 600, fontSize: '12px'}} tickMargin={12} />
                  <YAxis stroke="var(--text-secondary)" tick={{fill: 'var(--text-secondary)', fontWeight: 600, fontSize: '12px'}} tickMargin={12} width={45} />
                  <Tooltip 
                    contentStyle={{ backgroundColor: 'var(--card-bg)', border: '1px solid var(--accent-primary)', borderRadius: '12px', color: 'var(--text-primary)', boxShadow: '0 8px 24px var(--shadow-color)' }} 
                    itemStyle={{ color: 'var(--accent-primary)', fontWeight: 700 }}
                    labelStyle={{ color: 'var(--text-secondary)', fontWeight: 600, marginBottom: '6px' }}
                  />
                  <Legend wrapperStyle={{paddingTop: '20px', fontWeight: 600, color: 'var(--text-primary)'}} />
                  <Line type="monotone" dataKey="Signal" stroke="var(--accent-primary)" dot={false} strokeWidth={3} />
                  {data[0] && data[0].Message !== null && (
                    <Line type="step" dataKey="Message" stroke="var(--accent-secondary)" dot={false} strokeWidth={2.5} strokeDasharray="6 6" opacity={0.85} />
                  )}
                  {data[0] && data[0].I_channel !== null && (
                    <Line type="step" dataKey="I_channel" stroke="#8b5cf6" dot={false} strokeWidth={2} opacity={0.7} />
                  )}
                  {data[0] && data[0].Q_channel !== null && (
                    <Line type="step" dataKey="Q_channel" stroke="#f43f5e" dot={false} strokeWidth={2} opacity={0.7} />
                  )}
                </LineChart>
              </ResponsiveContainer>

              {constellationData && (
                <div style={{width: "100%", padding: "24px 0 0 0", borderTop: "1px solid var(--card-border)"}}>
                  <h4 style={{textAlign: "center", marginBottom: "16px", color: "var(--text-primary)"}}>I/Q Constellation Scatter Representation</h4>
                  <ResponsiveContainer width="100%" height={350}>
                    <ScatterChart margin={{ top: 20, right: 20, bottom: 20, left: 20 }}>
                      <CartesianGrid strokeDasharray="3 3" stroke="var(--card-border)" />
                      <XAxis type="number" dataKey="I" name="In-Phase" domain={[-2, 2]} stroke="var(--text-secondary)" tick={{fill: "var(--text-secondary)", fontWeight: 600}} />
                      <YAxis type="number" dataKey="Q" name="Quadrature" domain={[-2, 2]} stroke="var(--text-secondary)" tick={{fill: "var(--text-secondary)", fontWeight: 600}} />
                      <Tooltip cursor={{ strokeDasharray: '3 3' }} contentStyle={{backgroundColor: "var(--card-bg)", borderColor: "var(--accent-primary)", borderRadius: "8px", color: "var(--text-primary)"}} />
                      <ReferenceLine y={0} stroke="var(--text-secondary)" opacity={0.5} />
                      <ReferenceLine x={0} stroke="var(--text-secondary)" opacity={0.5} />
                      <Scatter name="Symbols" data={constellationData} fill="var(--accent-secondary)" />
                    </ScatterChart>
                  </ResponsiveContainer>
                </div>
              )}
            </>
          ) : (
            <div className="empty-chart" style={{color: 'var(--text-secondary)', fontWeight: 600}}>Adjust parameters to initialize frequency simulation.</div>
          )}
        </div>
      </div>
    </div>
  );
};

export default SignalVisualizer;
