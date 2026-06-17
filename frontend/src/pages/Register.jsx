import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { register } from "../services/api";

export default function Register() {
  const [pseudo, setPseudo] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    if (password.length < 6) { setError("Mot de passe trop court (minimum 6 caractères)"); return; }
    setLoading(true);
    try {
      await register(pseudo, email, password);
      navigate("/home");
    } catch (err) {
      setError(err.message || "Erreur lors de la création du compte");
    } finally {
      setLoading(false);
    }
  };

  const steps = ["Créez votre compte", "Explorez les marchés", "Obtenez des prédictions IA"];

  return (
    <div className="min-h-screen bg-gradient-to-br from-teal-600 via-teal-500 to-emerald-500 flex items-center justify-center p-4">
      <div className="w-full max-w-4xl bg-white rounded-3xl shadow-2xl overflow-hidden flex">
        <div className="hidden lg:flex flex-1 bg-gradient-to-br from-teal-600 to-emerald-600 flex-col items-center justify-center p-12 text-white">
          <div className="w-20 h-20 bg-white/20 rounded-2xl flex items-center justify-center mb-6">
            <svg className="w-10 h-10" fill="currentColor" viewBox="0 0 24 24">
              <path d="M3 9.5L12 3l9 6.5V21H3V9.5z"/>
              <path d="M9 21V12h6v9" opacity="0.6"/>
            </svg>
          </div>
          <h1 className="text-4xl font-bold mb-3">Rejoignez ImmoTrend</h1>
          <p className="text-white/80 text-center text-lg mb-10">3 étapes pour accéder à vos analyses</p>
          <div className="space-y-5 w-full max-w-xs">
            {steps.map((s, i) => (
              <div key={i} className="flex items-center gap-4">
                <div className="w-8 h-8 rounded-full bg-white text-teal-600 font-bold flex items-center justify-center text-sm flex-shrink-0">{i+1}</div>
                <span className="text-white/90">{s}</span>
              </div>
            ))}
          </div>
        </div>
        <div className="flex-1 flex items-center justify-center p-8 lg:p-12">
          <div className="w-full max-w-sm">
            <div className="lg:hidden text-center mb-8">
              <h1 className="text-3xl font-bold text-teal-600">ImmoTrend</h1>
            </div>
            <h2 className="text-3xl font-bold text-gray-800 mb-1">Créer un compte</h2>
            <p className="text-gray-400 mb-8">C'est gratuit et prend 30 secondes</p>

            {error && (
              <div className="mb-4 p-3 bg-red-50 border border-red-200 rounded-xl text-red-600 text-sm flex items-center gap-2">
                <span>⚠️</span> {error}
              </div>
            )}

            <form onSubmit={handleSubmit} className="space-y-5">
              <div>
                <label className="block text-sm font-semibold text-gray-700 mb-2">Pseudo</label>
                <input type="text" required placeholder="Votre pseudo" value={pseudo}
                  onChange={e => setPseudo(e.target.value)} minLength={2}
                  className="w-full border border-gray-200 rounded-xl py-3 px-4 focus:outline-none focus:ring-2 focus:ring-teal-500 bg-gray-50 transition"/>
              </div>
              <div>
                <label className="block text-sm font-semibold text-gray-700 mb-2">Email</label>
                <input type="email" required placeholder="votre@email.com" value={email}
                  onChange={e => setEmail(e.target.value)}
                  className="w-full border border-gray-200 rounded-xl py-3 px-4 focus:outline-none focus:ring-2 focus:ring-teal-500 bg-gray-50 transition"/>
              </div>
              <div>
                <label className="block text-sm font-semibold text-gray-700 mb-2">Mot de passe <span className="text-gray-400 font-normal">(min. 6 caractères)</span></label>
                <input type="password" required placeholder="••••••••" value={password}
                  onChange={e => setPassword(e.target.value)} minLength={6}
                  className="w-full border border-gray-200 rounded-xl py-3 px-4 focus:outline-none focus:ring-2 focus:ring-teal-500 bg-gray-50 transition"/>
                {password.length > 0 && (
                  <div className="mt-2 flex gap-1">
                    {[1,2,3].map(i => (
                      <div key={i} className={`h-1 flex-1 rounded-full transition-colors ${
                        password.length >= i*3 ? (password.length >= 9 ? 'bg-green-400' : 'bg-yellow-400') : 'bg-gray-200'}`}/>
                    ))}
                  </div>
                )}
              </div>
              <button type="submit" disabled={loading}
                className="w-full bg-teal-500 hover:bg-teal-600 disabled:opacity-60 text-white font-semibold py-4 rounded-xl transition text-lg shadow-lg shadow-teal-200 flex items-center justify-center gap-2">
                {loading ? <><svg className="animate-spin w-5 h-5" fill="none" viewBox="0 0 24 24"><circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"/><path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"/></svg> Création...</> : "Créer mon compte →"}
              </button>
            </form>
            <p className="text-center mt-6 text-gray-500">
              Déjà inscrit ?{" "}
              <Link to="/login" className="text-teal-600 font-semibold hover:underline">Se connecter</Link>
            </p>
            <Link to="/" className="block text-center mt-3 text-gray-400 hover:text-gray-600 text-sm">← Retour à l'accueil</Link>
          </div>
        </div>
      </div>
    </div>
  );
}
