import { useParams, useNavigate } from "react-router-dom";
import { useState, useEffect } from "react";
import { XAxis, YAxis, ResponsiveContainer, Tooltip, CartesianGrid, ReferenceLine, Area, AreaChart } from "recharts";
import { cities } from "../data/cities";
import { getPrediction, getPriceHistory, getUrbanProjects, addFavori, removeFavori, getFavoris } from "../services/api";

function Badge({ label, color }) {
  const colors = { positif: "bg-green-100 text-green-700", "très positif": "bg-emerald-100 text-emerald-700", negatif: "bg-red-100 text-red-700" };
  return <span className={`text-xs px-2 py-0.5 rounded-full font-semibold ${colors[color] || "bg-gray-100 text-gray-600"}`}>{label}</span>;
}

export default function CityDetail() {
  const { id } = useParams();
  const navigate = useNavigate();
  const city = cities.find(c => c.id === id);
  const cityName = city?.name;

  const [prediction, setPrediction] = useState(null);
  const [history, setHistory] = useState(null);
  const [projects, setProjects] = useState([]);
  const [loadingPredict, setLoadingPredict] = useState(false);
  const [loadingHistory, setLoadingHistory] = useState(true);
  const [error, setError] = useState(null);
  const [isFavori, setIsFavori] = useState(false);
  useEffect(() => {
    if (!cityName) return;
    getPriceHistory(cityName)
      .then(d => {
        if (d.history?.length) setHistory(d.history);
      })
      .catch(() => {
        setHistory(null);
      })
      .finally(() => setLoadingHistory(false));
    getUrbanProjects(cityName)
      .then(d => setProjects(d.projects || []))
      .catch(() => {
        setProjects([]);
      });
    getFavoris()
      .then(d => setIsFavori((d.favoris || []).includes(cityName)))
      .catch(() => {
        setIsFavori(false);
      });
  }, [cityName]);

  const toggleFavori = async () => {
    try {
      if (isFavori) { await removeFavori(city.name); setIsFavori(false); }
      else { await addFavori(city.name); setIsFavori(true); }
    } catch {
      setError("Impossible de mettre a jour les favoris");
    }
  };

  const fetchPrediction = async () => {
    setLoadingPredict(true); setError(null);
    try {
      const data = await getPrediction(city.name, true);
      if (data.prediction?.error) throw new Error(data.prediction.error);
      setPrediction(data.prediction);
    } catch (err) {
      setError(err.message || "Erreur lors de la prédiction");
    } finally {
      setLoadingPredict(false);
    }
  };

  if (!city) return (
    <div className="min-h-screen flex items-center justify-center bg-gray-50">
      <div className="text-center">
        <p className="text-6xl mb-4">🏙️</p>
        <p className="text-xl text-gray-600 mb-4">Ville non trouvée</p>
        <button onClick={() => navigate("/home")} className="text-teal-500 font-semibold">← Retour</button>
      </div>
    </div>
  );

  const chartData = history
    ? history.map(h => ({ mois: h.date.slice(0,7), prix: Number(h.prix_m2) }))
    : city.data;

  const lastPrice = chartData[chartData.length - 1]?.prix || city.prixMoyen;
  const firstPrice = chartData[0]?.prix;
  const totalEvol = (((lastPrice - firstPrice) / firstPrice) * 100).toFixed(1);

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Navbar */}
      <nav className="bg-white shadow-sm sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-6 py-4 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <button onClick={() => navigate("/home")} className="text-gray-400 hover:text-teal-500 transition">
              <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 19l-7-7 7-7"/></svg>
            </button>
            <div className="w-8 h-8 bg-teal-500 rounded-lg flex items-center justify-center">
              <svg className="w-4 h-4 text-white" fill="currentColor" viewBox="0 0 24 24"><path d="M3 9.5L12 3l9 6.5V21H3V9.5z"/></svg>
            </div>
            <span className="font-bold text-gray-800">ImmoTrend</span>
          </div>
          <div className="flex items-center gap-3">
            <button onClick={toggleFavori}
              className={`flex items-center gap-2 px-4 py-2 rounded-xl text-sm font-semibold transition ${isFavori ? 'bg-yellow-100 text-yellow-700 hover:bg-yellow-200' : 'bg-gray-100 text-gray-600 hover:bg-gray-200'}`}>
              {isFavori ? "⭐ Favori" : "☆ Ajouter aux favoris"}
            </button>
            <button onClick={fetchPrediction} disabled={loadingPredict}
              className="flex items-center gap-2 bg-teal-500 hover:bg-teal-600 disabled:opacity-60 text-white font-semibold px-5 py-2 rounded-xl transition shadow-sm">
              {loadingPredict
                ? <><svg className="animate-spin w-4 h-4" fill="none" viewBox="0 0 24 24"><circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"/><path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"/></svg> Analyse...</>
                : <>🤖 Prédiction IA</>}
            </button>
          </div>
        </div>
      </nav>

      {/* Hero image */}
      <div className="relative h-56 overflow-hidden">
        <img src={city.image} alt={city.name} className="w-full h-full object-cover"/>
        <div className="absolute inset-0 bg-gradient-to-t from-black/70 via-black/20 to-transparent"/>
        <div className="absolute bottom-0 left-0 p-8">
          <h1 className="text-4xl font-bold text-white">{city.name}</h1>
          <p className="text-white/70 mt-1">Analyse du marché immobilier · Données DVF officielles</p>
        </div>
      </div>

      <div className="max-w-7xl mx-auto px-6 py-8 space-y-6">

        {/* Erreur */}
        {error && (
          <div className="bg-red-50 border border-red-200 rounded-2xl p-4 flex items-center gap-3">
            <span className="text-2xl">⚠️</span>
            <div>
              <p className="font-semibold text-red-700">Erreur de prédiction</p>
              <p className="text-red-500 text-sm">{error}</p>
            </div>
          </div>
        )}

        {/* Prédiction IA */}
        {prediction && !prediction.error && (
          <div className="bg-gradient-to-br from-teal-600 to-emerald-600 rounded-3xl p-6 text-white shadow-xl">
            <div className="flex items-center justify-between mb-5">
              <div>
                <h2 className="text-xl font-bold">🤖 Prédiction IA — 6 prochains mois</h2>
                <p className="text-teal-200 text-sm mt-1">Analyse par Llama 3.3 70B via Groq</p>
              </div>
              <span className={`px-4 py-2 rounded-full text-sm font-bold ${
                prediction.tendance === 'hausse' ? 'bg-green-500/30 text-green-200' :
                prediction.tendance === 'baisse' ? 'bg-red-500/30 text-red-200' :
                'bg-yellow-500/30 text-yellow-200'}`}>
                {prediction.tendance === 'hausse' ? '📈' : prediction.tendance === 'baisse' ? '📉' : '➡️'} {prediction.tendance}
              </span>
            </div>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-3 mb-5">
              {[
                { label: "Prix estimé", value: `${prediction.prix_estime?.toLocaleString("fr-FR")} €/m²` },
                { label: "Confiance IA", value: `${prediction.confiance}%` },
                { label: "Fourchette basse", value: `${prediction.intervalle_bas?.toLocaleString("fr-FR")} €` },
                { label: "Fourchette haute", value: `${prediction.intervalle_haut?.toLocaleString("fr-FR")} €` },
              ].map((s, i) => (
                <div key={i} className="bg-white/10 rounded-2xl p-4">
                  <p className="text-teal-200 text-xs mb-1">{s.label}</p>
                  <p className="text-xl font-bold">{s.value}</p>
                </div>
              ))}
            </div>
            <div className="bg-white/10 rounded-2xl p-4 mb-4">
              <p className="text-teal-200 text-xs mb-2 font-semibold">💬 ANALYSE</p>
              <p className="text-white leading-relaxed">{prediction.analyse}</p>
            </div>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              <div className="bg-white/10 rounded-2xl p-4">
                <p className="text-teal-200 text-xs mb-3 font-semibold">✅ FACTEURS POSITIFS</p>
                <ul className="space-y-1.5">
                  {prediction.facteurs_positifs?.map((f,i) => <li key={i} className="text-sm text-green-100 flex gap-2"><span>+</span>{f}</li>)}
                </ul>
              </div>
              <div className="bg-white/10 rounded-2xl p-4">
                <p className="text-teal-200 text-xs mb-3 font-semibold">⚠️ FACTEURS DE RISQUE</p>
                <ul className="space-y-1.5">
                  {prediction.facteurs_negatifs?.map((f,i) => <li key={i} className="text-sm text-orange-100 flex gap-2"><span>-</span>{f}</li>)}
                </ul>
              </div>
            </div>
          </div>
        )}

        {/* Graphique + stats */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="lg:col-span-2 bg-white rounded-2xl p-6 shadow-sm">
            <div className="flex items-center justify-between mb-5">
              <div>
                <h2 className="text-lg font-bold text-gray-800">Évolution des prix</h2>
                <p className="text-gray-400 text-sm">{history ? "Données temps réel (DB)" : "Données de démonstration"}</p>
              </div>
              <span className={`text-sm font-bold px-3 py-1 rounded-full ${
                Number(totalEvol) >= 0 ? 'bg-green-100 text-green-700' : 'bg-red-100 text-red-700'}`}>
                {Number(totalEvol) >= 0 ? "+" : ""}{totalEvol}% sur la période
              </span>
            </div>
            {loadingHistory ? (
              <div className="h-64 flex items-center justify-center">
                <div className="animate-spin w-8 h-8 border-4 border-teal-500 border-t-transparent rounded-full"/>
              </div>
            ) : (
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={chartData}>
                    <defs>
                      <linearGradient id="grad" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="5%" stopColor="#14b8a6" stopOpacity={0.15}/>
                        <stop offset="95%" stopColor="#14b8a6" stopOpacity={0}/>
                      </linearGradient>
                    </defs>
                    <CartesianGrid strokeDasharray="3 3" stroke="#f5f5f5"/>
                    <XAxis dataKey="mois" tick={{ fontSize: 11, fill: "#9ca3af" }}/>
                    <YAxis domain={["dataMin - 100", "dataMax + 200"]} tick={{ fontSize: 11, fill: "#9ca3af" }}/>
                    <Tooltip formatter={v => [`${v.toLocaleString("fr-FR")} €/m²`, "Prix"]} contentStyle={{ borderRadius: "12px", border: "1px solid #e5e7eb" }}/>
                    {prediction?.prix_estime && (
                      <ReferenceLine y={prediction.prix_estime} stroke="#14b8a6" strokeDasharray="6 3"
                        label={{ value: `Prévision: ${prediction.prix_estime?.toLocaleString("fr-FR")}€`, position: "insideTopRight", fontSize: 11, fill: "#14b8a6" }}/>
                    )}
                    <Area type="monotone" dataKey="prix" stroke="#14b8a6" strokeWidth={3} fill="url(#grad)" dot={{ fill: "#14b8a6", r: 4 }} activeDot={{ r: 6 }}/>
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            )}
          </div>

          <div className="space-y-4">
            {[
              { label: "Prix moyen actuel", value: `${city.prixMoyen.toLocaleString("fr-FR")} €/m²`, icon: "🏡" },
              { label: "Annonces en vente", value: city.annoncesEnVente, icon: "📋" },
            ].map((s, i) => (
              <div key={i} className="bg-white rounded-2xl p-6 shadow-sm">
                <p className="text-gray-400 text-sm flex items-center gap-2"><span>{s.icon}</span>{s.label}</p>
                <p className="text-3xl font-bold text-gray-800 mt-2">{s.value}</p>
              </div>
            ))}
            {prediction?.prix_estime && (
              <div className="bg-teal-50 border-2 border-teal-200 rounded-2xl p-6">
                <p className="text-teal-600 text-sm font-semibold flex items-center gap-2">🎯 Prix prévu (6 mois)</p>
                <p className="text-3xl font-bold text-teal-700 mt-2">{prediction.prix_estime?.toLocaleString("fr-FR")} €/m²</p>
                <p className="text-teal-500 text-sm mt-1 font-medium">
                  {prediction.prix_estime > city.prixMoyen
                    ? `+${(((prediction.prix_estime - city.prixMoyen) / city.prixMoyen) * 100).toFixed(1)}% estimé`
                    : `${(((prediction.prix_estime - city.prixMoyen) / city.prixMoyen) * 100).toFixed(1)}% estimé`}
                </p>
              </div>
            )}
          </div>
        </div>

        {/* Projets urbains */}
        {projects.length > 0 && (
          <div className="bg-white rounded-2xl p-6 shadow-sm">
            <h2 className="text-lg font-bold text-gray-800 mb-5">🏗️ Projets urbains à venir</h2>
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {projects.map((p, i) => (
                <div key={i} className="border border-gray-100 rounded-xl p-4 hover:border-teal-200 hover:bg-teal-50/30 transition">
                  <div className="flex items-start justify-between mb-2">
                    <span className="text-xs font-semibold text-gray-400 uppercase tracking-wider">{p.type}</span>
                    <Badge label={p.impact_estime} color={p.impact_estime}/>
                  </div>
                  <p className="font-semibold text-gray-800 mb-1">{p.nom}</p>
                  {p.description && <p className="text-gray-400 text-xs mb-2 line-clamp-2">{p.description}</p>}
                  {p.date_prevue && (
                    <p className="text-xs text-gray-400 flex items-center gap-1">
                      📅 {new Date(p.date_prevue).toLocaleDateString("fr-FR", { year: "numeric", month: "long" })}
                    </p>
                  )}
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
