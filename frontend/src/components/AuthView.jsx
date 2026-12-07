import React, { useState } from 'react';
import { api, setStoredToken } from '../api';

export default function AuthView({ onAuthenticated }) {
  const [mode, setMode] = useState('login'); // 'login' | 'register'
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [fullName, setFullName] = useState('');
  const [labName, setLabName] = useState('');
  const [email, setEmail] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError('');
    try {
      let res;
      if (mode === 'login') {
        res = await api.login({ username, password });
      } else {
        res = await api.register({
          username,
          password,
          full_name: fullName || username,
          lab_name: labName || 'MY DIAGNOSTIC LABORATORY',
          email,
        });
      }
      setStoredToken(res.token);
      onAuthenticated(res.user);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const quickDemoLogin = async () => {
    setLoading(true);
    setError('');
    try {
      const res = await api.login({ username: 'demo', password: 'demo123' });
      setStoredToken(res.token);
      onAuthenticated(res.user);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="auth-shell">
      <div className="auth-card">
        <div className="auth-header">
          <div className="auth-logo">LIS</div>
          <h1>Dynamic Laboratory System</h1>
          <p>Multi-User Pathology Reports, Billing, Doctor Commissions &amp; Machine Bridge</p>
        </div>

        <div className="auth-tabs">
          <button
            type="button"
            className={mode === 'login' ? 'active' : ''}
            onClick={() => {
              setMode('login');
              setError('');
            }}
          >
            Login
          </button>
          <button
            type="button"
            className={mode === 'register' ? 'active' : ''}
            onClick={() => {
              setMode('register');
              setError('');
            }}
          >
            Create New User / Lab
          </button>
        </div>

        {error && (
          <div className="card" style={{ background: '#fee2e2', color: '#991b1b', padding: 10, marginBottom: 12 }}>
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit}>
          <div style={{ marginBottom: 12 }}>
            <label>Username *</label>
            <input
              required
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              placeholder="e.g. demo or citylab"
            />
          </div>

          {mode === 'register' && (
            <>
              <div style={{ marginBottom: 12 }}>
                <label>Your Full Name *</label>
                <input
                  required
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  placeholder="e.g. Dr. Rajesh Verma"
                />
              </div>
              <div style={{ marginBottom: 12 }}>
                <label>Laboratory Name *</label>
                <input
                  required
                  value={labName}
                  onChange={(e) => setLabName(e.target.value)}
                  placeholder="e.g. SHARMA DIAGNOSTIC CENTRE"
                />
              </div>
              <div style={{ marginBottom: 12 }}>
                <label>Email (Optional)</label>
                <input
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="lab@example.com"
                />
              </div>
            </>
          )}

          <div style={{ marginBottom: 16 }}>
            <label>Password *</label>
            <input
              required
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Enter password"
            />
          </div>

          <button className="btn" style={{ width: '100%', padding: '11px' }} type="submit" disabled={loading}>
            {loading ? 'Please wait...' : mode === 'login' ? 'Sign In to My Lab' : 'Create My Private Lab Account'}
          </button>
        </form>

        <div className="auth-demo-box">
          <div style={{ fontSize: 12, color: '#475569', marginBottom: 8 }}>
            Client Demo Testing ke liye 1-Click Login ya apna naya personal account banayein (har user ki settings &amp; records bilkul alag safe rahenge):
          </div>
          <button
            type="button"
            className="btn secondary"
            style={{ width: '100%' }}
            onClick={quickDemoLogin}
            disabled={loading}
          >
            1-Click Demo Login (demo / demo123)
          </button>
        </div>
      </div>
    </div>
  );
}
