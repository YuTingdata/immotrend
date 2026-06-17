import { Link } from "react-router-dom";

export default function Welcome() {
  return (
    <div className="min-h-screen bg-gradient-to-br from-teal-500 to-teal-700 flex">
      {/* Left Side - Branding */}
      <div className="flex-1 flex flex-col items-center justify-center text-white p-12">
        <div className="w-24 h-24 bg-white/20 rounded-3xl flex items-center justify-center mb-8">
          <svg className="w-12 h-12" fill="currentColor" viewBox="0 0 24 24">
            <path d="M12 2L2 7v10l10 5 10-5V7L12 2zm0 2.5L19 8l-7 3.5L5 8l7-3.5zM4 9.5l7 3.5v7l-7-3.5v-7zm9 10.5v-7l7-3.5v7l-7 3.5z"/>
          </svg>
        </div>
        <h1 className="text-5xl font-bold mb-4">ImmoTrend</h1>
        <p className="text-2xl opacity-90 text-center max-w-md">
          Anticipe les tendances immobilières grâce à l'intelligence artificielle
        </p>
      </div>

      {/* Right Side - Actions */}
      <div className="flex-1 flex items-center justify-center bg-white/10 backdrop-blur-sm">
        <div className="w-full max-w-md p-12">
          <h2 className="text-3xl font-bold text-white mb-8 text-center">Bienvenue</h2>
          <div className="space-y-4">
            <Link 
              to="/register" 
              className="block w-full bg-white text-teal-600 font-semibold py-4 px-8 rounded-xl text-center text-lg hover:bg-gray-100 transition shadow-lg"
            >
              Commencer maintenant
            </Link>
            <Link 
              to="/login" 
              className="block w-full border-2 border-white text-white font-semibold py-4 px-8 rounded-xl text-center text-lg hover:bg-white/10 transition"
            >
              Se connecter
            </Link>
          </div>
          <p className="text-white/70 text-center mt-8">
            Analysez les marchés de Montpellier, Toulouse, Carcassonne et plus encore.
          </p>
        </div>
      </div>
    </div>
  );
}