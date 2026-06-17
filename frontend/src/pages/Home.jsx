import { useState, useEffect } from "react";
import { Link, useNavigate } from "react-router-dom";
import { cities } from "../data/cities";
import { getCurrentUser, logout, getFavoris } from "../services/api";

export default function Home() {
  const [search, setSearch] = useState("");
  const [user] = useState(() => getCurrentUser());
  const [favoris, setFavoris] = useState([]);
  const navigate = useNavigate();

  useEffect(() => {
    getFavoris()
      .then(d => setFavoris(d.favoris || []))
      .catch(() => {
        setFavoris([]);
      });
  }, []);

  const handleLogout = () => { logout(); navigate("/"); };

  const filtered = cities.filter(c =>
    c.name.toLowerCase().includes(search.toLowerCase())
  );

  const stats = [
    { icon: "📈", value: "+5.2%", label: "Évolution moyenne régionale", color: "bg-teal-50 text-teal-600" },
    { icon: "🏠", value: "814", label: "Annonces analysées", color: "bg-blue-50 text-blue-600" },
    { icon: "🤖", value: "4", label: "Marchés surveillés", color: "bg-purple-50 text-purple-600" },
  ];

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Navbar */}
      <nav className="bg-white shadow-sm sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-6 py-4 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 bg-teal-500 rounded-xl flex items-center justify-center">
              <svg className="w-5 h-5 text-white" fill="currentColor" viewBox="0 0 24 24">
                <path d="M3 9.5L12 3l9 6.5V21H3V9.5z"/>
              </svg>
            </div>
            <span className="text-xl font-bold text-gray-800">ImmoTrend</span>
          </div>
          <div className="flex items-center gap-6">
            <span className="hidden md:block text-gray-400 text-sm">Données DVF officielles</span>
            <div className="flex items-center gap-3">
              <div className="w-9 h-9 bg-teal-100 rounded-full flex items-center justify-center">
                <span className="text-teal-700 font-bold text-sm">
                  {user?.pseudo?.[0]?.toUpperCase() || "?"}
                </span>
              </div>
              <div className="hidden md:block">
                <p className="text-sm font-semibold text-gray-700">{user?.pseudo || "Utilisateur"}</p>
                <p className="text-xs text-gray-400">{user?.email || ""}</p>
              </div>
              <button onClick={handleLogout}
                className="ml-2 text-sm text-gray-400 hover:text-red-500 transition font-medium">
                Déconnexion
              </button>
            </div>
          </div>
        </div>
      </nav>

      {/* Hero */}
      <div className="bg-gradient-to-r from-teal-600 to-emerald-500 text-white">
        <div className="max-w-7xl mx-auto px-6 py-14">
          <h1 className="text-4xl font-bold mb-2">
            Bonjour {user?.pseudo} 👋
          </h1>
          <p className="text-teal-100 text-lg mb-8">
            Explorez les tendances du marché immobilier en temps réel
          </p>
          <div className="max-w-xl relative">
            <svg className="absolute left-4 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z"/>
            </svg>
            <input value={search} onChange={e => setSearch(e.target.value)}
              placeholder="Rechercher une ville (ex: Montpellier, Toulouse…)"
              className="w-full pl-12 pr-4 py-4 rounded-2xl text-gray-800 focus:outline-none focus:ring-4 focus:ring-white/30 shadow-xl text-base"/>
          </div>
        </div>
      </div>

      <div className="max-w-7xl mx-auto px-6 py-10">
        {/* Stats */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-5 mb-12">
          {stats.map((s, i) => (
            <div key={i} className="bg-white rounded-2xl p-6 shadow-sm flex items-center gap-4">
              <div className={`w-14 h-14 rounded-2xl flex items-center justify-center text-2xl ${s.color}`}>
                {s.icon}
              </div>
              <div>
                <p className="text-3xl font-bold text-gray-800">{s.value}</p>
                <p className="text-gray-400 text-sm mt-0.5">{s.label}</p>
              </div>
            </div>
          ))}
        </div>

        {/* Villes */}
        <div className="flex items-center justify-between mb-6">
          <div>
            <h2 className="text-2xl font-bold text-gray-800">
              {search ? `Résultats pour "${search}"` : "Marchés en tendance"}
            </h2>
            <p className="text-gray-400 mt-1">Cliquez sur une ville pour voir l'analyse complète + prédictions IA</p>
          </div>
        </div>

        {filtered.length === 0 ? (
          <div className="text-center py-20 text-gray-400">
            <p className="text-5xl mb-4">🔍</p>
            <p className="text-xl">Aucune ville trouvée pour "{search}"</p>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
            {filtered.map(city => {
              const isFavori = favoris.includes(city.name);
              const trend = city.data[city.data.length - 1].prix - city.data[0].prix;
              const trendPct = ((trend / city.data[0].prix) * 100).toFixed(1);
              return (
                <Link key={city.id} to={`/city/${city.id}`}
                  className="bg-white rounded-2xl overflow-hidden shadow-sm hover:shadow-xl transition-all duration-300 group hover:-translate-y-1">
                  <div className="relative">
                    <img src={city.image} alt={city.name} className="w-full h-44 object-cover group-hover:scale-105 transition-transform duration-500"/>
                    <div className="absolute inset-0 bg-gradient-to-t from-black/40 to-transparent"/>
                    <div className="absolute top-3 right-3 bg-white/95 backdrop-blur-sm px-3 py-1 rounded-full shadow-sm">
                      <span className="text-sm font-bold text-teal-600">{city.prixMoyen.toLocaleString("fr-FR")} €/m²</span>
                    </div>
                    {isFavori && (
                      <div className="absolute top-3 left-3 bg-yellow-400 p-1.5 rounded-full">
                        <span className="text-xs">⭐</span>
                      </div>
                    )}
                  </div>
                  <div className="p-5">
                    <h3 className="text-lg font-bold text-gray-800 mb-3">{city.name}</h3>
                    <div className="flex items-center justify-between text-sm">
                      <span className="text-gray-400">{city.annoncesEnVente} annonces</span>
                      <span className={`font-semibold px-2 py-0.5 rounded-full text-xs ${
                        trend >= 0 ? 'bg-green-100 text-green-700' : 'bg-red-100 text-red-700'}`}>
                        {trend >= 0 ? "↗" : "↘"} {trend >= 0 ? "+" : ""}{trendPct}%
                      </span>
                    </div>
                    <div className="mt-3 pt-3 border-t border-gray-50 flex items-center gap-1.5">
                      <span className="w-2 h-2 rounded-full bg-green-400 animate-pulse"/>
                      <span className="text-xs text-gray-400">Prédiction IA disponible</span>
                    </div>
                  </div>
                </Link>
              );
            })}
          </div>
        )}

        {/* Info bloc */}
        <div className="mt-16 bg-gradient-to-r from-teal-600 to-emerald-500 rounded-3xl p-8 text-white flex flex-col md:flex-row items-center justify-between gap-6">
          <div>
            <h3 className="text-2xl font-bold mb-2">Comment fonctionnent les prédictions ?</h3>
            <p className="text-teal-100 max-w-xl">
              Notre IA analyse les données DVF (Demandes de Valeurs Foncières) officielles, 
              les projets urbains locaux et les tendances historiques pour prédire l'évolution 
              des prix sur 6 mois avec un intervalle de confiance.
            </p>
          </div>
          <div className="flex-shrink-0 bg-white/20 rounded-2xl p-5 text-center">
            <p className="text-4xl font-bold">🤖</p>
            <p className="text-sm mt-2 text-teal-100">Llama 3.3 70B<br/>via Groq</p>
          </div>
        </div>
      </div>
    </div>
  );
}
