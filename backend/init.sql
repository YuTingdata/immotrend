-- ─────────────────────────────────────────────────────────────────
-- ImmoTrend — Schéma base de données
-- ─────────────────────────────────────────────────────────────────

CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    pseudo VARCHAR(50) NOT NULL,
    email VARCHAR(255) NOT NULL UNIQUE,
    hashed_password VARCHAR(255) NOT NULL,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS prix_historique (
    id SERIAL PRIMARY KEY,
    ville VARCHAR(100) NOT NULL,
    quartier VARCHAR(100),
    date DATE NOT NULL,
    prix_m2 DECIMAL(10,2) NOT NULL,
    nb_transactions INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS projets_urbains (
    id SERIAL PRIMARY KEY,
    ville VARCHAR(100) NOT NULL,
    nom VARCHAR(255) NOT NULL,
    type VARCHAR(100),
    description TEXT,
    date_prevue DATE,
    impact_estime VARCHAR(50),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS favoris (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
    ville VARCHAR(100) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(user_id, ville)
);

INSERT INTO prix_historique (ville, date, prix_m2, nb_transactions) VALUES
('Montpellier','2022-01-01',2980,420),('Montpellier','2022-04-01',3020,460),
('Montpellier','2022-07-01',3060,490),('Montpellier','2022-10-01',3080,470),
('Montpellier','2023-01-01',3050,430),('Montpellier','2023-04-01',3100,450),
('Montpellier','2023-07-01',3150,520),('Montpellier','2023-10-01',3200,480),
('Montpellier','2024-01-01',3250,510),('Montpellier','2024-04-01',3300,540),
('Toulouse','2022-01-01',3050,580),('Toulouse','2022-04-01',3100,610),
('Toulouse','2022-07-01',3150,640),('Toulouse','2022-10-01',3180,620),
('Toulouse','2023-01-01',3150,590),('Toulouse','2023-04-01',3200,620),
('Toulouse','2023-07-01',3280,680),('Toulouse','2023-10-01',3350,650),
('Toulouse','2024-01-01',3400,700),('Toulouse','2024-04-01',3424,720),
('Carcassonne','2022-01-01',1250,110),('Carcassonne','2022-04-01',1280,118),
('Carcassonne','2022-07-01',1310,125),('Carcassonne','2022-10-01',1330,120),
('Carcassonne','2023-01-01',1320,115),('Carcassonne','2023-04-01',1350,120),
('Carcassonne','2023-07-01',1380,135),('Carcassonne','2023-10-01',1410,128),
('Carcassonne','2024-01-01',1440,140),('Carcassonne','2024-04-01',1461,145),
('Perpignan','2022-01-01',1480,165),('Perpignan','2022-04-01',1510,175),
('Perpignan','2022-07-01',1540,182),('Perpignan','2022-10-01',1560,178),
('Perpignan','2023-01-01',1550,170),('Perpignan','2023-04-01',1580,180),
('Perpignan','2023-07-01',1610,195),('Perpignan','2023-10-01',1640,188),
('Perpignan','2024-01-01',1660,200),('Perpignan','2024-04-01',1675,210);

INSERT INTO projets_urbains (ville, nom, type, description, date_prevue, impact_estime) VALUES
('Montpellier','Extension ligne 5 tramway','Transport','Prolongement vers le nord de la métropole','2025-06-01','positif'),
('Montpellier','Nouveau quartier Cambacérès','Urbanisme','Éco-quartier mixte de 3000 logements','2025-12-01','positif'),
('Montpellier','Gare TGV Sud de France - Extension','Transport','Doublement de la capacité d''accueil','2026-03-01','très positif'),
('Toulouse','Ligne 3 métro','Transport','Nouvelle ligne automatique vers l''aéroport','2028-01-01','très positif'),
('Toulouse','Toulouse Aerospace Express','Transport','Liaison rapide zone aéronautique','2026-06-01','positif'),
('Toulouse','Écoquartier Guillaumet','Urbanisme','Reconversion friche industrielle','2025-09-01','positif'),
('Perpignan','Rénovation centre-ville','Urbanisme','Réhabilitation du centre historique','2025-03-01','positif'),
('Perpignan','Nouveau parc des expositions','Infrastructure','Centre de congrès moderne','2025-12-01','positif'),
('Carcassonne','Zone commerciale La Bouriette','Commerce','Nouvelle zone commerciale et services','2025-06-01','positif');
