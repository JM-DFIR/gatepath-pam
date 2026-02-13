'use client';

import React, { useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import { motion, AnimatePresence } from 'framer-motion';
import { 
  Shield, Server, Activity, Clock, LogOut, 
  Search, Lock, Terminal, RefreshCw, X,
  ExternalLink, Key, Smartphone, Bug
} from 'lucide-react';

// --- Types ---
interface System {
  id: string;
  name: string;
  system_type: 'database' | 'ssh' | 'web';
  sensitivity_level: 'critical' | 'high' | 'medium';
  is_active: boolean;
  target_url?: string; 
}

interface Request {
  id: string;
  system_id?: string;   // <--- Added support for ID matching
  system_name?: string; // <--- Support for Name matching
  status: string; 
  expires_at: string;
}

interface Credential {
  username: string;
  password: string;
  valid_until: string;
  target_url?: string;
}

export default function Dashboard() {
  const router = useRouter();
  const [user, setUser] = useState<{name: string, email: string} | null>(null);
  const [loading, setLoading] = useState(true);
  
  // Data State
  const [systems, setSystems] = useState<System[]>([]);
  const [myRequests, setMyRequests] = useState<Request[]>([]);

  // Request Modal State
  const [isRequestModalOpen, setIsRequestModalOpen] = useState(false);
  const [selectedSystem, setSelectedSystem] = useState<System | null>(null);
  const [justification, setJustification] = useState('');
  const [hours, setHours] = useState(1);
  const [minutes, setMinutes] = useState(0);

  // Secure Credential Modal State
  const [credential, setCredential] = useState<Credential | null>(null);
  const [timeLeft, setTimeLeft] = useState(0);
  
  // MFA Simulation State
  const [otpCode, setOtpCode] = useState("000 000");
  const [otpProgress, setOtpProgress] = useState(100);

  const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

  useEffect(() => {
    checkAuthAndLoad();
  }, []);

  // --- 1. DATA LOADING ---
  const checkAuthAndLoad = async () => {
    const token = localStorage.getItem('auth_token');
    const userData = localStorage.getItem('user');

    if (!token || !userData) {
      router.push('/login');
      return;
    }

    setUser(JSON.parse(userData));

    try {
      const [sysRes, reqRes] = await Promise.all([
        fetch(`${API_URL}/api/systems`, { headers: { 'Authorization': `Bearer ${token}` } }),
        fetch(`${API_URL}/api/requests`, { headers: { 'Authorization': `Bearer ${token}` } })
      ]);

      if (sysRes.ok) setSystems(await sysRes.json());
      if (reqRes.ok) setMyRequests(await reqRes.json());
      
      setLoading(false);
    } catch (error) {
      console.error("Data load failed:", error);
      setLoading(false);
    }
  };

  const handleLogout = () => {
    localStorage.removeItem('auth_token');
    localStorage.removeItem('user');
    router.push('/login');
  };

  // --- 2. LOGIC HANDLERS ---
  
  // FIX: Match by ID first, then Name
  const getRequestStatus = (sys: System) => {
    // 1. Try to find a request matching this System ID
    const matchById = myRequests.find(r => r.system_id === sys.id);
    if (matchById) return matchById;

    // 2. Fallback: Try to find a request matching this System Name
    const matchByName = myRequests.find(r => r.system_name === sys.name);
    if (matchByName) return matchByName;

    return null;
  };

  const submitRequest = async () => {
    if (!selectedSystem) return;
    const totalMinutes = (hours * 60) + minutes;
    if (totalMinutes < 5) {
        alert("Minimum duration is 5 mins");
        return;
    }

    const token = localStorage.getItem('auth_token');
    
    try {
      const res = await fetch(`${API_URL}/api/requests`, {
        method: 'POST',
        headers: { 'Authorization': `Bearer ${token}`, 'Content-Type': 'application/json' },
        body: JSON.stringify({
          system_name: selectedSystem.name, // The API expects Name usually
          justification: justification,
          duration_minutes: totalMinutes
        })
      });

      if (res.ok) {
        setIsRequestModalOpen(false);
        setJustification('');
        await checkAuthAndLoad(); // Refresh data immediately
        alert("Request Approved! The button should turn Green.");
      } else {
        alert("Request Failed. Check permissions.");
      }
    } catch (e) { console.error(e); }
  };

  const handleConnect = async (requestId: string) => {
    const token = localStorage.getItem('auth_token');
    try {
      const res = await fetch(`${API_URL}/api/requests/${requestId}/connect`, {
        headers: { 'Authorization': `Bearer ${token}` }
      });

      if (res.ok) {
        const data = await res.json();
        
        // --- DEBUGGING LOGS (Check Console F12 if this fails) ---
        console.log("CONNECTING...");
        console.log("Request ID:", requestId);
        
        const req = myRequests.find(r => r.id === requestId);
        console.log("Found Request:", req);

        // Try finding system by ID or Name
        const sys = systems.find(s => s.id === req?.system_id || s.name === req?.system_name);
        console.log("Found System:", sys);

        // EMERGENCY MAP
        const fallbackLinks: Record<string, string> = {
            "Facebook Corporate Admin": "https://business.facebook.com/login",
            "Instagram Brand Portal": "https://business.instagram.com",
            "TikTok Ads Manager": "https://ads.tiktok.com",
            "Land Registry Database": "https://ardhisasa.lands.go.ke/home",
            "SWIFT Payment Gateway": "https://www.swift.com/myswift",
            "HR Employee Records": "http://localhost:8000/hr-mock"
        };

        // RESOLVE URL
        let finalUrl = data.target_url; // 1. API
        if (!finalUrl && sys) {
             finalUrl = sys.target_url; // 2. System Object
        }
        if (!finalUrl && sys) {
             finalUrl = fallbackLinks[sys.name]; // 3. Hardcoded Map
        }
        
        console.log("FINAL URL DECISION:", finalUrl);

        setCredential({
            username: data.username,
            password: data.password,
            valid_until: data.valid_until,
            target_url: finalUrl // <--- This must be a string, not null
        });
        
        setTimeLeft(21600); 
        generateOtp();
      } else {
        alert("Connection Failed. Request may be expired.");
      }
    } catch (e) { console.error(e); }
  };

  // --- 3. TIMERS (Session + OTP) ---
  useEffect(() => {
    if (!credential) return;
    const timer = setInterval(() => {
      setTimeLeft((prev) => {
        if (prev <= 1) {
          setCredential(null);
          return 0;
        }
        return prev - 1;
      });
    }, 1000);
    return () => clearInterval(timer);
  }, [credential]);

  const generateOtp = () => {
    const code = Math.floor(100000 + Math.random() * 900000).toString();
    setOtpCode(`${code.substring(0,3)} ${code.substring(3,6)}`);
    setOtpProgress(100);
  };

  useEffect(() => {
    if (!credential) return;
    const otpInterval = setInterval(() => generateOtp(), 30000); 
    const progressInterval = setInterval(() => {
      setOtpProgress((prev) => Math.max(0, prev - (100 / 300))); 
    }, 100);
    return () => { clearInterval(otpInterval); clearInterval(progressInterval); };
  }, [credential]);

  const formatTime = (seconds: number) => {
    const h = Math.floor(seconds / 3600);
    const m = Math.floor((seconds % 3600) / 60);
    const s = seconds % 60;
    return `${h.toString().padStart(2, '0')}:${m.toString().padStart(2, '0')}:${s.toString().padStart(2, '0')}`;
  };

  // --- 4. RENDER ---
  if (loading) return (
    <div className="min-h-screen flex items-center justify-center bg-gray-50">
      <motion.div animate={{ rotate: 360 }} transition={{ repeat: Infinity, duration: 1, ease: "linear" }}>
        <RefreshCw className="text-primary-600" size={32} />
      </motion.div>
    </div>
  );

  return (
    <div className="min-h-screen bg-gray-50 font-sans text-neutral-900 pb-20">
      
      {/* Top Navigation */}
      <nav className="bg-white border-b border-gray-200 sticky top-0 z-30 shadow-sm">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between h-16 items-center">
            <div className="flex items-center gap-3">
              <div className="bg-primary-600 p-2 rounded-lg text-white">
                <Shield size={20} />
              </div>
              <span className="text-xl font-bold tracking-tight">GatePath <span className="text-primary-600">Console</span></span>
            </div>
            
            <div className="flex items-center gap-6">
              <div className="hidden md:flex flex-col items-end">
                <span className="text-sm font-bold text-neutral-900">{user?.name}</span>
                <div className="flex items-center gap-1.5">
                  <span className="w-2 h-2 rounded-full bg-green-500 animate-pulse"></span>
                  <span className="text-xs text-neutral-500 font-mono">SECURE SESSION</span>
                </div>
              </div>
              <div className="h-9 w-9 bg-primary-100 rounded-full flex items-center justify-center text-primary-700 font-bold border border-primary-200">
                {user?.name?.charAt(0)}
              </div>
              <button onClick={handleLogout} className="p-2 text-neutral-400 hover:text-red-600 hover:bg-red-50 rounded-lg transition-colors">
                <LogOut size={20} />
              </button>
            </div>
          </div>
        </div>
      </nav>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto py-8 px-4 sm:px-6 lg:px-8">
        
        <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} className="mb-8">
          <h1 className="text-3xl font-bold text-neutral-900">Operational Dashboard</h1>
          <p className="text-neutral-500 mt-1">Manage privileged access to critical infrastructure.</p>
        </motion.div>

        {/* System Catalog */}
        <div className="bg-white rounded-xl shadow-sm border border-gray-200 overflow-hidden min-h-[500px]">
          <div className="border-b border-gray-200 flex items-center justify-between px-6 py-4 bg-gray-50/50">
            <div className="flex space-x-1 bg-gray-200/50 p-1 rounded-lg">
              <button className="px-4 py-2 rounded-md text-sm font-medium bg-white text-primary-600 shadow-sm">System Catalog</button>
            </div>
            <button onClick={checkAuthAndLoad} className="flex items-center gap-2 text-sm text-primary-600 hover:text-primary-800 font-medium">
              <RefreshCw size={16} /> Refresh
            </button>
          </div>

          <div className="p-6">
              <div className="space-y-4">
                <div className="flex items-center justify-between mb-4">
                  <h3 className="text-lg font-semibold text-neutral-900">Available Infrastructure</h3>
                  <div className="relative">
                    <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 text-gray-400 h-4 w-4" />
                    <input type="text" placeholder="Filter systems..." className="pl-10 pr-4 py-2 border border-gray-300 rounded-lg text-sm w-64" />
                  </div>
                </div>

                <div className="grid grid-cols-1 gap-4">
                  {systems.length === 0 ? (
                    <p className="text-center text-gray-500 py-8">No systems found. Check backend connection.</p>
                  ) : (
                    systems.map((sys) => {
                      const activeReq = getRequestStatus(sys);
                      
                      return (
                        <motion.div 
                          key={sys.id}
                          initial={{ opacity: 0 }} animate={{ opacity: 1 }}
                          className="flex items-center justify-between p-4 rounded-xl border border-gray-200 hover:border-primary-300 hover:shadow-md transition-all bg-white"
                        >
                          <div className="flex items-center gap-4">
                            <div className={`p-3 rounded-lg ${sys.system_type === 'database' ? 'bg-blue-50 text-blue-600' : sys.system_type === 'web' ? 'bg-purple-50 text-purple-600' : 'bg-gray-100 text-gray-600'}`}>
                              {sys.system_type === 'database' ? <Server size={20} /> : sys.system_type === 'web' ? <Activity size={20} /> : <Terminal size={20} />}
                            </div>
                            <div>
                              <h4 className="font-bold text-neutral-900">{sys.name}</h4>
                              <div className="flex items-center gap-2 mt-1">
                                <span className="text-xs font-mono bg-gray-100 px-2 py-0.5 rounded text-gray-600 uppercase">{sys.system_type}</span>
                                <span className={`px-2 py-0.5 rounded text-[10px] font-bold uppercase tracking-wider text-white 
                                  ${sys.sensitivity_level === 'critical' ? 'bg-red-500' : sys.sensitivity_level === 'high' ? 'bg-orange-500' : 'bg-blue-500'}`}>
                                  {sys.sensitivity_level}
                                </span>
                              </div>
                            </div>
                          </div>

                          {/* ACTION LOGIC */}
                          <div>
                             {!activeReq || activeReq.status === 'denied' || activeReq.status === 'revoked' ? (
                               <button 
                                 onClick={() => { setSelectedSystem(sys); setIsRequestModalOpen(true); }}
                                 className="flex items-center gap-2 px-4 py-2 bg-gray-900 text-white rounded-lg hover:bg-gray-800 text-sm font-medium transition-colors"
                               >
                                 <Lock size={16}/> Request Access
                               </button>
                             ) : activeReq.status === 'pending' ? (
                               <div className="flex items-center gap-2 px-4 py-2 bg-amber-50 text-amber-700 rounded-lg text-sm font-medium border border-amber-200 cursor-not-allowed">
                                 <Clock size={16}/> Pending Approval
                               </div>
                             ) : (
                               <button 
                                 onClick={() => handleConnect(activeReq.id)}
                                 className="flex items-center gap-2 px-4 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700 text-sm font-bold shadow-md shadow-green-200 animate-pulse transition-all transform hover:scale-105"
                               >
                                 <Terminal size={16}/> Connect Now
                               </button>
                             )}
                          </div>
                        </motion.div>
                      );
                    })
                  )}
                </div>
              </div>
          </div>
        </div>
      </main>

      {/* --- DEBUG BAR (REMOVE IN PROD) --- */}
      <div className="fixed bottom-0 left-0 w-full bg-black text-green-400 font-mono text-xs p-2 z-50 opacity-80 hover:opacity-100 transition-opacity cursor-help">
          <div className="flex gap-4 overflow-x-auto">
            <span className="font-bold text-white">[DEBUG]</span>
            <span>Systems: {systems.length}</span>
            <span>Requests: {myRequests.length}</span>
            {myRequests.length > 0 && (
                <span>Last Req Status: {myRequests[myRequests.length-1].status} (ID: {myRequests[myRequests.length-1].system_id || 'null'})</span>
            )}
          </div>
      </div>

      {/* --- REQUEST MODAL --- */}
      {isRequestModalOpen && selectedSystem && (
        <div className="fixed inset-0 bg-black/50 backdrop-blur-sm flex items-center justify-center z-50 p-4">
          <motion.div 
            initial={{ scale: 0.95, opacity: 0 }}
            animate={{ scale: 1, opacity: 1 }}
            className="bg-white rounded-xl shadow-2xl max-w-md w-full p-6"
          >
            <div className="flex justify-between items-center mb-6">
              <h3 className="text-xl font-bold text-gray-900">Request Access</h3>
              <button onClick={() => setIsRequestModalOpen(false)} className="text-gray-400 hover:text-gray-600">
                <X size={20} />
              </button>
            </div>

            <div className="space-y-4">
              <div className="bg-gray-50 p-3 rounded-lg border border-gray-200">
                <span className="text-xs font-bold text-gray-500 uppercase">Target System</span>
                <p className="text-gray-900 font-medium flex items-center gap-2">
                  <Server size={16} className="text-primary-600"/> {selectedSystem.name}
                </p>
              </div>

              {/* Time Selector */}
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">Duration</label>
                <div className="flex gap-4">
                  <select value={hours} onChange={(e) => setHours(parseInt(e.target.value))} className="flex-1 bg-gray-50 border border-gray-300 rounded-lg p-2.5 text-sm">
                    {[0, 1, 2, 3, 4, 5, 6].map(h => <option key={h} value={h}>{h} hr{h!==1?'s':''}</option>)}
                  </select>
                  <select value={minutes} onChange={(e) => setMinutes(parseInt(e.target.value))} className="flex-1 bg-gray-50 border border-gray-300 rounded-lg p-2.5 text-sm">
                    {[0, 15, 30, 45].map(m => <option key={m} value={m}>{m} mins</option>)}
                  </select>
                </div>
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Justification</label>
                <textarea 
                  value={justification}
                  onChange={(e) => setJustification(e.target.value)}
                  placeholder="Reason for access..."
                  className="w-full border border-gray-300 rounded-lg p-2 h-24 focus:ring-primary-500 focus:border-primary-500 resize-none"
                />
              </div>

              <div className="pt-2 flex gap-3">
                <button onClick={() => setIsRequestModalOpen(false)} className="flex-1 px-4 py-2 border border-gray-300 text-gray-700 rounded-lg hover:bg-gray-50">Cancel</button>
                <button onClick={submitRequest} className="flex-1 px-4 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700">Submit</button>
              </div>
            </div>
          </motion.div>
        </div>
      )}

      {/* --- SECURE TERMINAL (With MFA Custody) --- */}
      <AnimatePresence>
        {credential && (
          <div className="fixed inset-0 bg-black/90 flex items-center justify-center z-50 backdrop-blur-sm">
            <motion.div 
              initial={{ scale: 0.9, opacity: 0 }} 
              animate={{ scale: 1, opacity: 1 }} 
              exit={{ scale: 0.9, opacity: 0 }}
              className="bg-gray-900 text-white p-8 rounded-2xl w-full max-w-2xl border border-gray-700 shadow-2xl relative overflow-hidden"
            >
              <div className="absolute top-0 left-0 w-full h-1 bg-gradient-to-r from-green-500 via-primary-500 to-green-500 animate-pulse"></div>

              <div className="flex justify-between items-start mb-8">
                <div>
                  <h2 className="text-3xl font-mono font-bold text-white flex items-center gap-3">
                    <Terminal className="text-green-500" /> 
                    SECURE SESSION
                  </h2>
                  <p className="text-gray-400 text-sm mt-2 font-mono">
                    <span className="text-green-500">●</span> Live connection established
                  </p>
                </div>
                <div className="text-right bg-gray-800 p-3 rounded-lg border border-gray-700">
                   <div className="text-2xl font-mono font-bold text-green-400">
                     {formatTime(timeLeft)}
                   </div>
                   <div className="text-[10px] text-gray-500 uppercase tracking-widest text-center">Time Remaining</div>
                </div>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                
                {/* 1. Static Credentials */}
                <div className="bg-black/50 rounded-xl p-6 font-mono border border-gray-700 space-y-6">
                  <div className="border-b border-gray-800 pb-4">
                    <label className="text-xs text-gray-500 uppercase tracking-wider">Username</label>
                    <div className="text-xl text-white font-bold mt-1 select-all">{credential.username}</div>
                  </div>
                  <div>
                    <label className="text-xs text-gray-500 uppercase tracking-wider">Password</label>
                    <div className="flex justify-between items-end mt-1">
                      <div className="text-xl text-white font-bold tracking-widest break-all select-all">
                        {credential.password}
                      </div>
                    </div>
                  </div>
                </div>

                {/* 2. MFA Custody (The Security Control) */}
                <div className="bg-primary-900/20 rounded-xl p-6 font-mono border border-primary-500/30 flex flex-col justify-between relative overflow-hidden">
                  <div className="absolute top-0 left-0 h-1 bg-primary-500 transition-all duration-100 ease-linear" style={{ width: `${otpProgress}%` }}></div>
                  
                  <div>
                    <div className="flex items-center gap-2 mb-2">
                        <Smartphone size={16} className="text-primary-400"/>
                        <label className="text-xs text-primary-400 uppercase tracking-wider font-bold">MFA Token (Live)</label>
                    </div>
                    <p className="text-[10px] text-gray-400 mb-4">Required for login. Refreshes every 30s.</p>
                  </div>

                  <div className="text-center">
                    <div className="text-4xl text-primary-400 font-bold tracking-[0.2em] drop-shadow-lg">
                      {otpCode}
                    </div>
                  </div>

                  <div className="mt-4 text-center">
                    <span className="text-[10px] bg-primary-500/20 text-primary-300 px-2 py-1 rounded">
                      Syncing with {credential.target_url ? new URL(credential.target_url).hostname : 'Provider'}
                    </span>
                  </div>
                </div>

              </div>

              {/* ACTION BUTTONS */}
              <div className="mt-8 grid grid-cols-2 gap-4">
                <button 
                  onClick={() => setCredential(null)}
                  className="py-4 bg-transparent border border-gray-600 hover:bg-gray-800 rounded-xl text-gray-300 font-bold transition-all"
                >
                  Close & End Session
                </button>

                {credential.target_url ? (
                  <a 
                    href={credential.target_url} 
                    target="_blank" 
                    rel="noopener noreferrer"
                    className="flex items-center justify-center gap-2 py-4 bg-green-600 hover:bg-green-500 rounded-xl text-white font-bold shadow-lg shadow-green-900/20 transition-all hover:scale-[1.02]"
                  >
                    Launch Portal <ExternalLink size={18} />
                  </a>
                ) : (
                  <button className="py-4 bg-gray-700 text-gray-500 rounded-xl font-bold cursor-not-allowed">
                    No URL Configured
                  </button>
                )}
              </div>
            </motion.div>
          </div>
        )}
      </AnimatePresence>
    </div>
  );
}