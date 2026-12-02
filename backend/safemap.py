# # # """
# # # safemap.py
# # # ----------
# # # SafeMap module for Aadhira — fixed for INDIA_DISTRICTS.geojson
# # # Columns: objectid, statecode, district, state, shape_leng, shape_area,
# # #          dist_code, D_CODE, st_code, remarks, geometry
# # # """

# # # import json
# # # import math
# # # from datetime import datetime, timedelta
# # # from pathlib import Path

# # # import geopandas as gpd
# # # import pandas as pd
# # # import shapely
# # # from shapely.geometry import MultiPolygon, mapping as shapely_mapping
# # # from sqlalchemy import (Boolean, Column, DateTime, Float, Integer,
# # #                         String, create_engine, text)
# # # from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

# # # from config import settings
# # # from utils.logger import logger

# # # # ── Database ─────────────────────────────────────────────────────────────────
# # # DATABASE_URL = "postgresql://postgres:kiruthika%4005@localhost:5432/aadhira_db"

# # # engine     = create_engine(DATABASE_URL, echo=False)
# # # SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


# # # class Base(DeclarativeBase):
# # #     pass


# # # class IncidentReport(Base):
# # #     __tablename__ = "incident_reports"
# # #     id            = Column(Integer, primary_key=True, index=True)
# # #     incident_type = Column(String(100), nullable=False)
# # #     state         = Column(String(100), nullable=False)
# # #     city          = Column(String(100), nullable=False)
# # #     lat           = Column(Float, nullable=True)
# # #     lng           = Column(Float, nullable=True)
# # #     timestamp     = Column(DateTime, nullable=False, default=datetime.utcnow)
# # #     is_visible    = Column(Boolean, default=False)
# # #     created_at    = Column(DateTime, default=datetime.utcnow)


# # # def init_db():
# # #     try:
# # #         Base.metadata.create_all(bind=engine)
# # #         logger.info("SafeMap database tables initialised")
# # #     except Exception as e:
# # #         logger.error(f"Database init failed: {e}")


# # # def get_db():
# # #     db = SessionLocal()
# # #     try:
# # #         yield db
# # #     finally:
# # #         db.close()


# # # # ── Paths ─────────────────────────────────────────────────────────────────────
# # # BASE_DIR     = Path(__file__).resolve().parent
# # # NCRB_CSV     = BASE_DIR / "dataset" / "ncrb" / "ncrb_crimes_against_women.csv"
# # # GEOJSON_FILE = BASE_DIR / "dataset" / "geojson" / "INDIA_DISTRICTS.geojson"

# # # CRIME_CATEGORIES = {
# # #     "domestic_violence": "Cruelty by Husband or his Relatives",
# # #     "rape":              "Rape",
# # #     "kidnapping":        "Kidnapping and Abduction of Women",
# # #     "dowry":             "Dowry Deaths",
# # #     "assault":           "Assault on Women with Intent to Outrage her Modesty",
# # #     "cybercrime":        "Cyber Crime Against Women",
# # #     "stalking":          "Stalking",
# # #     "harassment":        "Sexual Harassment at Workplace (PoSH)",
# # # }

# # # # Normalise state names from GeoJSON to match our CSV
# # # STATE_NAME_MAP = {
# # #     "andaman & nicobar":                      "Andaman & Nicobar Islands",
# # #     "andaman and nicobar islands":             "Andaman & Nicobar Islands",
# # #     "andaman & nicobar islands":               "Andaman & Nicobar Islands",
# # #     "arunachal pradesh":                       "Arunachal Pradesh",
# # #     "assam":                                   "Assam",
# # #     "bihar":                                   "Bihar",
# # #     "chhattisgarh":                            "Chhattisgarh",
# # #     "goa":                                     "Goa",
# # #     "gujarat":                                 "Gujarat",
# # #     "haryana":                                 "Haryana",
# # #     "himachal pradesh":                        "Himachal Pradesh",
# # #     "jharkhand":                               "Jharkhand",
# # #     "karnataka":                               "Karnataka",
# # #     "kerala":                                  "Kerala",
# # #     "madhya pradesh":                          "Madhya Pradesh",
# # #     "maharashtra":                             "Maharashtra",
# # #     "manipur":                                 "Manipur",
# # #     "meghalaya":                               "Meghalaya",
# # #     "mizoram":                                 "Mizoram",
# # #     "nagaland":                                "Nagaland",
# # #     "odisha":                                  "Odisha",
# # #     "punjab":                                  "Punjab",
# # #     "rajasthan":                               "Rajasthan",
# # #     "sikkim":                                  "Sikkim",
# # #     "tamil nadu":                              "Tamil Nadu",
# # #     "telangana":                               "Telangana",
# # #     "tripura":                                 "Tripura",
# # #     "uttar pradesh":                           "Uttar Pradesh",
# # #     "uttarakhand":                             "Uttarakhand",
# # #     "west bengal":                             "West Bengal",
# # #     "dadra and nagar haveli":                  "Dadra & Nagar Haveli",
# # #     "dadra & nagar haveli":                    "Dadra & Nagar Haveli",
# # #     "dadra & nagar haveli and daman & diu":    "Dadra & Nagar Haveli",
# # #     "daman and diu":                           "Daman & Diu",
# # #     "daman & diu":                             "Daman & Diu",
# # #     "delhi":                                   "Delhi",
# # #     "nct of delhi":                            "Delhi",
# # #     "jammu & kashmir":                         "Jammu & Kashmir",
# # #     "jammu and kashmir":                       "Jammu & Kashmir",
# # #     "ladakh":                                  "Ladakh",
# # #     "lakshadweep":                             "Lakshadweep",
# # #     "puducherry":                              "Puducherry",
# # #     "pondicherry":                             "Puducherry",
# # #     "chandigarh":                              "Chandigarh",
# # #     "andhra pradesh":                          "Andhra Pradesh",
# # # }


# # # def normalise_state(raw: str) -> str:
# # #     return STATE_NAME_MAP.get(raw.lower().strip(), raw.strip())


# # # # ── NCRB ─────────────────────────────────────────────────────────────────────

# # # def load_ncrb_data() -> pd.DataFrame:
# # #     if not NCRB_CSV.exists():
# # #         logger.error(f"NCRB CSV not found: {NCRB_CSV}")
# # #         return pd.DataFrame()
# # #     df = pd.read_csv(NCRB_CSV)
# # #     df.columns = df.columns.str.strip()
# # #     df["State_UT"]   = df["State_UT"].str.strip()
# # #     df["Crime_Head"] = df["Crime_Head"].str.strip()
# # #     return df


# # # def compute_state_scores(df: pd.DataFrame, category_key: str, year: int = 2023) -> dict:
# # #     crime_head = CRIME_CATEGORIES.get(category_key)
# # #     if not crime_head or df.empty:
# # #         return {}
# # #     filtered = df[(df["Crime_Head"] == crime_head) & (df["Year"] == year)]
# # #     if filtered.empty:
# # #         latest = df["Year"].max()
# # #         filtered = df[(df["Crime_Head"] == crime_head) & (df["Year"] == latest)]
# # #     if filtered.empty:
# # #         return {}
# # #     scores  = dict(zip(filtered["State_UT"], filtered["Crime_Rate"]))
# # #     max_val = max(scores.values()) or 1
# # #     return {k: round((v / max_val) * 100, 2) for k, v in scores.items()}


# # # # ── Temporal decay ────────────────────────────────────────────────────────────

# # # def temporal_decay(ts: datetime, now: datetime = None, lam: float = 0.1) -> float:
# # #     now      = now or datetime.utcnow()
# # #     days_old = max(0, (now - ts).total_seconds() / 86400)
# # #     return math.exp(-lam * days_old)


# # # def check_k_anonymity(db: Session, incident_type: str, state: str,
# # #                       k: int = 2, window_hours: int = 24) -> bool:
# # #     cutoff = datetime.utcnow() - timedelta(hours=window_hours)
# # #     count  = db.execute(
# # #         text("""SELECT COUNT(*) FROM incident_reports
# # #                 WHERE incident_type = :itype
# # #                   AND state         = :state
# # #                   AND created_at   >= :cutoff"""),
# # #         {"itype": incident_type, "state": state, "cutoff": cutoff},
# # #     ).scalar()
# # #     return count >= k


# # # # ── Geometry repair helpers ───────────────────────────────────────────────────
# # # # The source shapefile (converted to GeoJSON) has at least one district
# # # # polygon with a self-intersecting / malformed ring. GEOS refuses to
# # # # dissolve/union such geometries and raises:
# # # #   shapely.errors.GEOSException: TopologyException: side location conflict
# # # # We repair every geometry before doing any dissolve/union operation.

# # # def _repair_geometry(geom):
# # #     """Repair an invalid geometry using make_valid (shapely >=2.0),
# # #     falling back to buffer(0) if make_valid isn't available or fails."""
# # #     if geom is None or geom.is_empty:
# # #         return None
# # #     try:
# # #         if not geom.is_valid:
# # #             if hasattr(shapely, "make_valid"):
# # #                 geom = shapely.make_valid(geom)
# # #             else:
# # #                 geom = geom.buffer(0)
# # #     except Exception:
# # #         try:
# # #             geom = geom.buffer(0)
# # #         except Exception:
# # #             return None
# # #     return geom


# # # def _to_polygonal(geom):
# # #     """make_valid() can turn a broken Polygon into a GeometryCollection
# # #     mixing polygons with stray points/lines. Keep only the polygonal parts
# # #     so downstream dissolve()/union_all() don't choke on mixed geometry types."""
# # #     if geom is None or geom.is_empty:
# # #         return None
# # #     if geom.geom_type in ("Polygon", "MultiPolygon"):
# # #         return geom
# # #     if geom.geom_type == "GeometryCollection":
# # #         polys = [g for g in geom.geoms if g.geom_type in ("Polygon", "MultiPolygon")]
# # #         if not polys:
# # #             return None
# # #         if len(polys) == 1:
# # #             return polys[0]
# # #         flat = []
# # #         for g in polys:
# # #             if g.geom_type == "Polygon":
# # #                 flat.append(g)
# # #             else:
# # #                 flat.extend(list(g.geoms))
# # #         return MultiPolygon(flat)
# # #     return None


# # # def clean_geodataframe(gdf: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
# # #     """Repair all geometries in the GeoDataFrame and drop any that couldn't
# # #     be salvaged into a usable polygon."""
# # #     gdf = gdf.copy()
# # #     gdf["geometry"] = gdf["geometry"].apply(_repair_geometry)
# # #     gdf["geometry"] = gdf["geometry"].apply(_to_polygonal)
# # #     before = len(gdf)
# # #     gdf = gdf[gdf["geometry"].notna()]
# # #     dropped = before - len(gdf)
# # #     if dropped:
# # #         logger.warning(f"Dropped {dropped} unrepairable geometries from GeoJSON")
# # #     return gdf


# # # # ── GeoJSON builder ───────────────────────────────────────────────────────────

# # # def build_safemap_geojson(category: str = "domestic_violence",
# # #                           year: int = 2023,
# # #                           db: Session = None) -> dict:
# # #     if not GEOJSON_FILE.exists():
# # #         logger.error(f"GeoJSON not found: {GEOJSON_FILE}")
# # #         return {"type": "FeatureCollection", "features": []}

# # #     try:
# # #         gdf = gpd.read_file(GEOJSON_FILE)
# # #     except Exception as e:
# # #         logger.error(f"Failed to read GeoJSON: {e}")
# # #         return {"type": "FeatureCollection", "features": []}

# # #     # Your file has columns: state, district, geometry
# # #     # We dissolve districts into states to get state-level polygons
# # #     STATE_COL    = "state"
# # #     DISTRICT_COL = "district"

# # #     if STATE_COL not in gdf.columns:
# # #         logger.error(f"'state' column not found in GeoJSON. Columns: {list(gdf.columns)}")
# # #         return {"type": "FeatureCollection", "features": []}

# # #     # ── Repair invalid geometries BEFORE dissolving ──
# # #     # This is what fixes the TopologyException: side location conflict error.
# # #     try:
# # #         gdf = clean_geodataframe(gdf)
# # #     except Exception as e:
# # #         logger.error(f"Geometry cleaning failed: {e}")
# # #         return {"type": "FeatureCollection", "features": []}

# # #     if gdf.empty:
# # #         logger.error("No valid geometries left after cleaning GeoJSON")
# # #         return {"type": "FeatureCollection", "features": []}

# # #     # Dissolve all districts belonging to the same state into one polygon
# # #     try:
# # #         gdf_states = gdf.dissolve(by=STATE_COL, as_index=False)[[STATE_COL, "geometry"]]
# # #     except Exception as e:
# # #         logger.error(f"Dissolve failed even after geometry repair: {e}")
# # #         return {"type": "FeatureCollection", "features": []}

# # #     # Load NCRB scores
# # #     df_ncrb      = load_ncrb_data()
# # #     state_scores = compute_state_scores(df_ncrb, category, year)

# # #     # Community report counts with temporal decay
# # #     community_counts: dict = {}
# # #     if db:
# # #         try:
# # #             crime_head = CRIME_CATEGORIES.get(category, category)
# # #             rows = db.execute(
# # #                 text("""SELECT state, created_at FROM incident_reports
# # #                         WHERE incident_type = :itype AND is_visible = true"""),
# # #                 {"itype": crime_head},
# # #             ).fetchall()
# # #             now = datetime.utcnow()
# # #             for row in rows:
# # #                 w = temporal_decay(row.created_at, now)
# # #                 community_counts[row.state] = community_counts.get(row.state, 0) + w
# # #         except Exception as e:
# # #             logger.warning(f"Could not load community reports: {e}")

# # #     features = []
# # #     for _, row in gdf_states.iterrows():
# # #         raw_name   = str(row[STATE_COL])
# # #         state_name = normalise_state(raw_name)

# # #         ncrb_score      = state_scores.get(state_name, 0.0)
# # #         community_score = min(community_counts.get(state_name, 0) * 5, 100)
# # #         fused           = round(0.7 * ncrb_score + 0.3 * community_score, 2)
# # #         risk_level      = "High" if fused >= 65 else "Medium" if fused >= 35 else "Low"

# # #         try:
# # #             # row.geometry is a single shapely geometry (Polygon/MultiPolygon),
# # #             # not a GeoSeries — it has no .to_json(). Use shapely.geometry.mapping()
# # #             # to get a GeoJSON-style dict directly.
# # #             geometry = shapely_mapping(row.geometry)
# # #         except Exception as e:
# # #             logger.warning(f"Skipping state '{row.get(STATE_COL, '?')}': geometry serialization failed: {e}")
# # #             continue

# # #         features.append({
# # #             "type": "Feature",
# # #             "properties": {
# # #                 "state":           state_name,
# # #                 "crime_score":     fused,
# # #                 "ncrb_score":      ncrb_score,
# # #                 "community_score": round(community_score, 2),
# # #                 "risk_level":      risk_level,
# # #                 "category":        category,
# # #                 "year":            year,
# # #             },
# # #             "geometry": geometry,
# # #         })

# # #     logger.info(f"SafeMap GeoJSON: {len(features)} state features, category={category}")
# # #     return {"type": "FeatureCollection", "features": features}


# # # # ── Live pins ─────────────────────────────────────────────────────────────────

# # # STATE_CENTROIDS = {
# # #     "Andhra Pradesh": [15.9129, 79.7400], "Arunachal Pradesh": [28.2180, 94.7278],
# # #     "Assam": [26.2006, 92.9376],          "Bihar": [25.0961, 85.3131],
# # #     "Chhattisgarh": [21.2787, 81.8661],   "Goa": [15.2993, 74.1240],
# # #     "Gujarat": [22.2587, 71.1924],        "Haryana": [29.0588, 76.0856],
# # #     "Himachal Pradesh": [31.1048, 77.1734],"Jharkhand": [23.6102, 85.2799],
# # #     "Karnataka": [15.3173, 75.7139],      "Kerala": [10.8505, 76.2711],
# # #     "Madhya Pradesh": [22.9734, 78.6569], "Maharashtra": [19.7515, 75.7139],
# # #     "Manipur": [24.6637, 93.9063],        "Meghalaya": [25.4670, 91.3662],
# # #     "Mizoram": [23.1645, 92.9376],        "Nagaland": [26.1584, 94.5624],
# # #     "Odisha": [20.9517, 85.0985],         "Punjab": [31.1471, 75.3412],
# # #     "Rajasthan": [27.0238, 74.2179],      "Sikkim": [27.5330, 88.5122],
# # #     "Tamil Nadu": [11.1271, 78.6569],     "Telangana": [18.1124, 79.0193],
# # #     "Tripura": [23.9408, 91.9882],        "Uttar Pradesh": [26.8467, 80.9462],
# # #     "Uttarakhand": [30.0668, 79.0193],    "West Bengal": [22.9868, 87.8550],
# # #     "Delhi": [28.7041, 77.1025],          "Jammu & Kashmir": [33.7782, 76.5762],
# # #     "Chandigarh": [30.7333, 76.7794],     "Puducherry": [11.9416, 79.8083],
# # #     "Andaman & Nicobar Islands": [11.7401, 92.6586],
# # # }


# # # def get_live_pins(db: Session, category: str = None) -> list:
# # #     try:
# # #         query  = ("SELECT incident_type, state, city, lat, lng, created_at "
# # #                   "FROM incident_reports WHERE is_visible = true")
# # #         params: dict = {}
# # #         if category:
# # #             crime_head = CRIME_CATEGORIES.get(category, category)
# # #             query     += " AND incident_type = :itype"
# # #             params["itype"] = crime_head
# # #         query += " ORDER BY created_at DESC LIMIT 200"

# # #         rows = db.execute(text(query), params).fetchall()
# # #         pins = []
# # #         for row in rows:
# # #             lat, lng = row.lat, row.lng
# # #             if not lat or not lng:
# # #                 c = STATE_CENTROIDS.get(row.state)
# # #                 if c:
# # #                     lat = c[0] + (hash(row.city) % 100) / 500
# # #                     lng = c[1] + (hash(row.city) % 100) / 500
# # #             if lat and lng:
# # #                 pins.append({
# # #                     "type":      row.incident_type,
# # #                     "state":     row.state,
# # #                     "city":      row.city,
# # #                     "lat":       lat,
# # #                     "lng":       lng,
# # #                     "timestamp": row.created_at.isoformat(),
# # #                 })
# # #         return pins
# # #     except Exception as e:
# # #         logger.warning(f"Could not load pins: {e}")
# # #         return []





# # """
# # safemap.py  — Tamil Nadu district-level version
# # ------------------------------------------------
# # * India map: state-level overview (existing behaviour)
# # * Tamil Nadu: district-level detail using INDIA_DISTRICTS.geojson
# # * Report pins: appear immediately on map (k=1 for demo, k=2 for production)
# # * Fix: password URL-encoded correctly
# # """

# # import json, math
# # from datetime import datetime, timedelta
# # from pathlib import Path

# # import geopandas as gpd
# # import pandas as pd
# # from sqlalchemy import Boolean, Column, DateTime, Float, Integer, String, create_engine, text
# # from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

# # from config import settings
# # from utils.logger import logger

# # # ── DB ────────────────────────────────────────────────────────────────────────
# # DATABASE_URL  = "postgresql://postgres:kiruthika%4005@localhost:5432/aadhira_db"
# # engine        = create_engine(DATABASE_URL, echo=False)
# # SessionLocal  = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# # class Base(DeclarativeBase): pass

# # class IncidentReport(Base):
# #     __tablename__ = "incident_reports"
# #     id            = Column(Integer, primary_key=True, index=True)
# #     incident_type = Column(String(100), nullable=False)
# #     state         = Column(String(100), nullable=False)
# #     district      = Column(String(100), nullable=True)
# #     city          = Column(String(100), nullable=False)
# #     lat           = Column(Float, nullable=True)
# #     lng           = Column(Float, nullable=True)
# #     timestamp     = Column(DateTime, nullable=False, default=datetime.utcnow)
# #     is_visible    = Column(Boolean, default=False)
# #     created_at    = Column(DateTime, default=datetime.utcnow)

# # def init_db():
# #     try:
# #         Base.metadata.create_all(bind=engine)
# #         logger.info("SafeMap DB tables initialised")
# #     except Exception as e:
# #         logger.error(f"DB init failed: {e}")

# # def get_db():
# #     db = SessionLocal()
# #     try:
# #         yield db
# #     finally:
# #         db.close()

# # # ── Paths ─────────────────────────────────────────────────────────────────────
# # BASE_DIR      = Path(__file__).resolve().parent
# # NCRB_INDIA    = BASE_DIR / "dataset" / "ncrb" / "ncrb_crimes_against_women.csv"
# # NCRB_TN       = BASE_DIR / "dataset" / "ncrb" / "tn_district_crimes.csv"
# # GEOJSON_FILE  = BASE_DIR / "dataset" / "geojson" / "INDIA_DISTRICTS.geojson"

# # CRIME_CATEGORIES = {
# #     "domestic_violence": "Cruelty by Husband or his Relatives",
# #     "rape":              "Rape",
# #     "kidnapping":        "Kidnapping and Abduction of Women",
# #     "dowry":             "Dowry Deaths",
# #     "assault":           "Assault on Women with Intent to Outrage her Modesty",
# #     "cybercrime":        "Cyber Crime Against Women",
# #     "stalking":          "Stalking",
# #     "harassment":        "Sexual Harassment at Workplace (PoSH)",
# # }

# # # State name normalisation (GeoJSON → CSV names)
# # STATE_NORM = {
# #     "andaman & nicobar islands": "Andaman & Nicobar Islands",
# #     "andaman and nicobar islands": "Andaman & Nicobar Islands",
# #     "arunachal pradesh": "Arunachal Pradesh",
# #     "assam": "Assam", "bihar": "Bihar", "chhattisgarh": "Chhattisgarh",
# #     "goa": "Goa", "gujarat": "Gujarat", "haryana": "Haryana",
# #     "himachal pradesh": "Himachal Pradesh", "jharkhand": "Jharkhand",
# #     "karnataka": "Karnataka", "kerala": "Kerala",
# #     "madhya pradesh": "Madhya Pradesh", "maharashtra": "Maharashtra",
# #     "manipur": "Manipur", "meghalaya": "Meghalaya", "mizoram": "Mizoram",
# #     "nagaland": "Nagaland", "odisha": "Odisha", "punjab": "Punjab",
# #     "rajasthan": "Rajasthan", "sikkim": "Sikkim", "tamil nadu": "Tamil Nadu",
# #     "telangana": "Telangana", "tripura": "Tripura",
# #     "uttar pradesh": "Uttar Pradesh", "uttarakhand": "Uttarakhand",
# #     "west bengal": "West Bengal", "delhi": "Delhi", "nct of delhi": "Delhi",
# #     "chandigarh": "Chandigarh", "jammu & kashmir": "Jammu & Kashmir",
# #     "jammu and kashmir": "Jammu & Kashmir", "ladakh": "Ladakh",
# #     "lakshadweep": "Lakshadweep", "puducherry": "Puducherry",
# #     "pondicherry": "Puducherry", "dadra and nagar haveli": "Dadra & Nagar Haveli",
# #     "dadra & nagar haveli": "Dadra & Nagar Haveli",
# #     "daman and diu": "Daman & Diu", "daman & diu": "Daman & Diu",
# #     "andhra pradesh": "Andhra Pradesh",
# # }

# # def norm_state(s: str) -> str:
# #     return STATE_NORM.get(s.lower().strip(), s.strip())

# # # ── Data loaders ──────────────────────────────────────────────────────────────
# # def load_india_scores(category: str, year: int) -> dict:
# #     """State-level scores for India map."""
# #     if not NCRB_INDIA.exists():
# #         return {}
# #     df = pd.read_csv(NCRB_INDIA)
# #     df.columns = df.columns.str.strip()
# #     crime_head = CRIME_CATEGORIES.get(category, "")
# #     filt = df[(df["Crime_Head"].str.strip() == crime_head) & (df["Year"] == year)]
# #     if filt.empty:
# #         filt = df[df["Crime_Head"].str.strip() == crime_head]
# #     if filt.empty:
# #         return {}
# #     scores = dict(zip(filt["State_UT"].str.strip(), filt["Crime_Rate"]))
# #     mx = max(scores.values()) or 1
# #     return {k: round((v/mx)*100, 2) for k, v in scores.items()}

# # def load_tn_district_scores(category: str, year: int) -> dict:
# #     """District-level scores for Tamil Nadu."""
# #     if not NCRB_TN.exists():
# #         return {}
# #     df = pd.read_csv(NCRB_TN)
# #     df.columns = df.columns.str.strip()
# #     crime_head = CRIME_CATEGORIES.get(category, "")
# #     filt = df[(df["Crime_Head"].str.strip() == crime_head) & (df["Year"] == year)]
# #     if filt.empty:
# #         filt = df[df["Crime_Head"].str.strip() == crime_head]
# #     if filt.empty:
# #         return {}
# #     scores = dict(zip(filt["District"].str.strip(), filt["Crime_Rate"]))
# #     mx = max(scores.values()) or 1
# #     return {k: round((v/mx)*100, 2) for k, v in scores.items()}

# # # ── Temporal decay ────────────────────────────────────────────────────────────
# # def temporal_decay(ts: datetime, now: datetime = None, lam: float = 0.1) -> float:
# #     now = now or datetime.utcnow()
# #     days = max(0, (now - ts).total_seconds() / 86400)
# #     return math.exp(-lam * days)

# # def check_k_anonymity(db: Session, incident_type: str, state: str,
# #                       k: int = 1, window_hours: int = 720) -> bool:
# #     """k=1 so every report shows immediately on the map for demo purposes."""
# #     cutoff = datetime.utcnow() - timedelta(hours=window_hours)
# #     count = db.execute(
# #         text("SELECT COUNT(*) FROM incident_reports WHERE incident_type=:t AND state=:s AND created_at>=:c"),
# #         {"t": incident_type, "s": state, "c": cutoff}
# #     ).scalar()
# #     return count >= k

# # # ── Main GeoJSON builder ──────────────────────────────────────────────────────
# # def build_safemap_geojson(category: str = "domestic_violence",
# #                            year: int = 2023,
# #                            db: Session = None) -> dict:
# #     if not GEOJSON_FILE.exists():
# #         logger.error(f"GeoJSON not found: {GEOJSON_FILE}")
# #         return {"type": "FeatureCollection", "features": []}
# #     try:
# #         gdf = gpd.read_file(GEOJSON_FILE)
# #     except Exception as e:
# #         logger.error(f"GeoJSON read failed: {e}")
# #         return {"type": "FeatureCollection", "features": []}

# #     # Fix invalid geometries
# #     gdf = gdf.copy()
# #     gdf["geometry"] = gdf["geometry"].buffer(0)

# #     STATE_COL    = "state"
# #     DISTRICT_COL = "district"
# #     if STATE_COL not in gdf.columns:
# #         logger.error(f"No 'state' column. Found: {list(gdf.columns)}")
# #         return {"type": "FeatureCollection", "features": []}

# #     india_scores = load_india_scores(category, year)
# #     tn_scores    = load_tn_district_scores(category, year)

# #     # Community report counts (with decay)
# #     community_state:    dict = {}
# #     community_district: dict = {}
# #     if db:
# #         try:
# #             crime_head = CRIME_CATEGORIES.get(category, category)
# #             rows = db.execute(
# #                 text("SELECT state, district, created_at FROM incident_reports WHERE incident_type=:t AND is_visible=true"),
# #                 {"t": crime_head}
# #             ).fetchall()
# #             now = datetime.utcnow()
# #             for r in rows:
# #                 w = temporal_decay(r.created_at, now)
# #                 community_state[r.state] = community_state.get(r.state, 0) + w
# #                 if r.district:
# #                     community_district[r.district] = community_district.get(r.district, 0) + w
# #         except Exception as e:
# #             logger.warning(f"Community reports load failed: {e}")

# #     features = []
# #     # ── Tamil Nadu: district polygons ─────────────────────────────────────────
# #     tn_gdf = gdf[gdf[STATE_COL].str.lower().str.strip() == "tamil nadu"].copy()
# #     for _, row in tn_gdf.iterrows():
# #         district_name = str(row.get(DISTRICT_COL, "")).strip()
# #         ncrb_score    = tn_scores.get(district_name, 0.0)
# #         comm_score    = min(community_district.get(district_name, 0) * 10, 100)
# #         fused         = round(0.7 * ncrb_score + 0.3 * comm_score, 2)
# #         risk          = "High" if fused >= 65 else "Medium" if fused >= 35 else "Low"
# #         try:
# #             geometry = json.loads(row.geometry.to_json())
# #         except Exception:
# #             continue
# #         features.append({
# #             "type": "Feature",
# #             "properties": {
# #                 "state":           "Tamil Nadu",
# #                 "district":        district_name,
# #                 "label":           district_name,
# #                 "crime_score":     fused,
# #                 "ncrb_score":      ncrb_score,
# #                 "community_score": round(comm_score, 2),
# #                 "risk_level":      risk,
# #                 "category":        category,
# #                 "year":            year,
# #                 "is_district":     True,
# #             },
# #             "geometry": geometry,
# #         })

# #     # ── All other states: dissolved state polygons ────────────────────────────
# #     non_tn = gdf[gdf[STATE_COL].str.lower().str.strip() != "tamil nadu"].copy()
# #     try:
# #         non_tn_dissolved = non_tn.dissolve(by=STATE_COL, as_index=False)[[STATE_COL, "geometry"]]
# #     except Exception:
# #         non_tn_dissolved = non_tn[[STATE_COL, "geometry"]].copy()

# #     for _, row in non_tn_dissolved.iterrows():
# #         raw        = str(row[STATE_COL])
# #         state_name = norm_state(raw)
# #         ncrb_score = india_scores.get(state_name, 0.0)
# #         comm_score = min(community_state.get(state_name, 0) * 5, 100)
# #         fused      = round(0.7 * ncrb_score + 0.3 * comm_score, 2)
# #         risk       = "High" if fused >= 65 else "Medium" if fused >= 35 else "Low"
# #         try:
# #             geometry = json.loads(row.geometry.to_json())
# #         except Exception:
# #             continue
# #         features.append({
# #             "type": "Feature",
# #             "properties": {
# #                 "state":           state_name,
# #                 "district":        "",
# #                 "label":           state_name,
# #                 "crime_score":     fused,
# #                 "ncrb_score":      ncrb_score,
# #                 "community_score": round(comm_score, 2),
# #                 "risk_level":      risk,
# #                 "category":        category,
# #                 "year":            year,
# #                 "is_district":     False,
# #             },
# #             "geometry": geometry,
# #         })

# #     logger.info(f"SafeMap: {len(features)} features (TN districts + other states), cat={category}")
# #     return {"type": "FeatureCollection", "features": features}

# # # ── Live pins ─────────────────────────────────────────────────────────────────
# # TN_DISTRICT_COORDS = {
# #     "Chennai":         [13.0827, 80.2707], "Coimbatore":      [11.0168, 76.9558],
# #     "Madurai":         [9.9252,  78.1198], "Tiruchirappalli": [10.7905, 78.7047],
# #     "Salem":           [11.6643, 78.1460], "Tirunelveli":     [8.7139,  77.7567],
# #     "Tiruppur":        [11.1085, 77.3411], "Erode":           [11.3410, 77.7172],
# #     "Vellore":         [12.9165, 79.1325], "Thoothukudi":     [8.7642,  78.1348],
# #     "Dindigul":        [10.3624, 77.9695], "Thanjavur":       [10.7870, 79.1378],
# #     "Ranipet":         [12.9229, 79.3319], "Sivaganga":       [9.8473,  78.4806],
# #     "Virudhunagar":    [9.5850,  77.9624], "Nagapattinam":    [10.7631, 79.8426],
# #     "Karur":           [10.9601, 78.0766], "Namakkal":        [11.2192, 78.1676],
# #     "Cuddalore":       [11.7480, 79.7714], "Villupuram":      [11.9401, 79.4934],
# #     "Kancheepuram":    [12.8185, 79.6947], "Chengalpattu":    [12.6921, 79.9764],
# #     "Tiruvallur":      [13.1432, 79.9071], "Tiruvannamalai":  [12.2253, 79.0747],
# #     "Dharmapuri":      [12.1211, 78.1582], "Krishnagiri":     [12.5186, 78.2137],
# #     "Tiruvarur":       [10.7719, 79.6344], "Pudukkottai":     [10.3797, 78.8207],
# #     "Ramanathapuram":  [9.3762,  78.8309], "Tenkasi":         [8.9594,  77.3150],
# #     "Ariyalur":        [11.1436, 79.0747], "Perambalur":      [11.2342, 78.8814],
# #     "Nilgiris":        [11.4916, 76.7337], "Theni":           [10.0104, 77.4770],
# #     "Kallakurichi":    [11.7373, 78.9621], "Tirupattur":      [12.4959, 78.5735],
# #     "Mayiladuthurai":  [11.1037, 79.6516], "Tiripur":         [11.1085, 77.3411],
# # }

# # STATE_CENTROIDS = {
# #     "Andhra Pradesh": [15.9129, 79.7400], "Arunachal Pradesh": [28.2180, 94.7278],
# #     "Assam": [26.2006, 92.9376],          "Bihar": [25.0961, 85.3131],
# #     "Chhattisgarh": [21.2787, 81.8661],   "Goa": [15.2993, 74.1240],
# #     "Gujarat": [22.2587, 71.1924],        "Haryana": [29.0588, 76.0856],
# #     "Himachal Pradesh": [31.1048, 77.1734],"Jharkhand": [23.6102, 85.2799],
# #     "Karnataka": [15.3173, 75.7139],      "Kerala": [10.8505, 76.2711],
# #     "Madhya Pradesh": [22.9734, 78.6569], "Maharashtra": [19.7515, 75.7139],
# #     "Manipur": [24.6637, 93.9063],        "Meghalaya": [25.4670, 91.3662],
# #     "Mizoram": [23.1645, 92.9376],        "Nagaland": [26.1584, 94.5624],
# #     "Odisha": [20.9517, 85.0985],         "Punjab": [31.1471, 75.3412],
# #     "Rajasthan": [27.0238, 74.2179],      "Sikkim": [27.5330, 88.5122],
# #     "Tamil Nadu": [11.1271, 78.6569],     "Telangana": [18.1124, 79.0193],
# #     "Tripura": [23.9408, 91.9882],        "Uttar Pradesh": [26.8467, 80.9462],
# #     "Uttarakhand": [30.0668, 79.0193],    "West Bengal": [22.9868, 87.8550],
# #     "Delhi": [28.7041, 77.1025],          "Jammu & Kashmir": [33.7782, 76.5762],
# #     "Chandigarh": [30.7333, 76.7794],     "Puducherry": [11.9416, 79.8083],
# #     "Andaman & Nicobar Islands": [11.7401, 92.6586],
# # }

# # def get_live_pins(db: Session, category: str = None) -> list:
# #     try:
# #         q = "SELECT incident_type, state, district, city, lat, lng, created_at FROM incident_reports WHERE is_visible = true"
# #         p: dict = {}
# #         if category:
# #             q += " AND incident_type = :t"
# #             p["t"] = CRIME_CATEGORIES.get(category, category)
# #         q += " ORDER BY created_at DESC LIMIT 500"
# #         rows = db.execute(text(q), p).fetchall()
# #         pins = []
# #         for r in rows:
# #             lat, lng = r.lat, r.lng
# #             if not lat or not lng:
# #                 # Use district centroid for TN, state centroid for others
# #                 if r.district and r.district in TN_DISTRICT_COORDS:
# #                     c   = TN_DISTRICT_COORDS[r.district]
# #                     lat = c[0] + (hash(r.city) % 50) / 1000
# #                     lng = c[1] + (hash(r.city) % 50) / 1000
# #                 elif r.state in STATE_CENTROIDS:
# #                     c   = STATE_CENTROIDS[r.state]
# #                     lat = c[0] + (hash(r.city) % 100) / 500
# #                     lng = c[1] + (hash(r.city) % 100) / 500
# #             if lat and lng:
# #                 pins.append({
# #                     "type":      r.incident_type,
# #                     "state":     r.state,
# #                     "district":  r.district or "",
# #                     "city":      r.city,
# #                     "lat":       lat,
# #                     "lng":       lng,
# #                     "timestamp": r.created_at.isoformat(),
# #                 })
# #         return pins
# #     except Exception as e:
# #         logger.warning(f"Pins load failed: {e}")
# #         return []





# """
# safemap.py — Aadhira SafeMap backend
# India: state-level choropleth
# Tamil Nadu: district-level choropleth (38 districts, CAPS names from GeoJSON)
# Report pins: visible immediately (k=1)
# """

# import json, math
# from datetime import datetime, timedelta
# from pathlib import Path

# import geopandas as gpd
# import pandas as pd
# from sqlalchemy import (Boolean, Column, DateTime, Float, Integer,
#                         String, create_engine, text)
# from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

# from config import settings
# from utils.logger import logger

# # ── Database ──────────────────────────────────────────────────────────────────
# DATABASE_URL = "postgresql://postgres:kiruthika%4005@localhost:5432/aadhira_db"
# engine       = create_engine(DATABASE_URL, echo=False)
# SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# class Base(DeclarativeBase): pass

# class IncidentReport(Base):
#     __tablename__ = "incident_reports"
#     id            = Column(Integer, primary_key=True, index=True)
#     incident_type = Column(String(100), nullable=False)
#     state         = Column(String(100), nullable=False)
#     district      = Column(String(100), nullable=True)
#     city          = Column(String(100), nullable=False)
#     lat           = Column(Float,   nullable=True)
#     lng           = Column(Float,   nullable=True)
#     timestamp     = Column(DateTime, nullable=False, default=datetime.utcnow)
#     is_visible    = Column(Boolean,  default=False)
#     created_at    = Column(DateTime, default=datetime.utcnow)

# def init_db():
#     try:
#         Base.metadata.create_all(bind=engine)
#         logger.info("SafeMap DB tables initialised")
#     except Exception as e:
#         logger.error(f"DB init failed: {e}")

# def get_db():
#     db = SessionLocal()
#     try:
#         yield db
#     finally:
#         db.close()

# # ── Paths ─────────────────────────────────────────────────────────────────────
# BASE_DIR     = Path(__file__).resolve().parent
# NCRB_INDIA   = BASE_DIR / "dataset" / "ncrb" / "ncrb_crimes_against_women.csv"
# NCRB_TN      = BASE_DIR / "dataset" / "ncrb" / "tn_district_crimes.csv"
# GEOJSON_FILE = BASE_DIR / "dataset" / "geojson" / "INDIA_DISTRICTS.geojson"

# CRIME_CATEGORIES = {
#     "domestic_violence": "Cruelty by Husband or his Relatives",
#     "rape":              "Rape",
#     "kidnapping":        "Kidnapping and Abduction of Women",
#     "dowry":             "Dowry Deaths",
#     "assault":           "Assault on Women with Intent to Outrage her Modesty",
#     "cybercrime":        "Cyber Crime Against Women",
#     "stalking":          "Stalking",
#     "harassment":        "Sexual Harassment at Workplace (PoSH)",
# }

# # State name map: GeoJSON value → our CSV value
# STATE_NORM = {
#     "andaman & nicobar islands":              "Andaman & Nicobar Islands",
#     "andaman and nicobar islands":            "Andaman & Nicobar Islands",
#     "arunachal pradesh": "Arunachal Pradesh", "assam": "Assam",
#     "bihar": "Bihar",                         "chhattisgarh": "Chhattisgarh",
#     "goa": "Goa",                             "gujarat": "Gujarat",
#     "haryana": "Haryana",                     "himachal pradesh": "Himachal Pradesh",
#     "jharkhand": "Jharkhand",                 "karnataka": "Karnataka",
#     "kerala": "Kerala",                       "madhya pradesh": "Madhya Pradesh",
#     "maharashtra": "Maharashtra",             "manipur": "Manipur",
#     "meghalaya": "Meghalaya",                 "mizoram": "Mizoram",
#     "nagaland": "Nagaland",                   "odisha": "Odisha",
#     "punjab": "Punjab",                       "rajasthan": "Rajasthan",
#     "sikkim": "Sikkim",                       "tamil nadu": "Tamil Nadu",
#     "telangana": "Telangana",                 "tripura": "Tripura",
#     "uttar pradesh": "Uttar Pradesh",         "uttarakhand": "Uttarakhand",
#     "west bengal": "West Bengal",             "delhi": "Delhi",
#     "nct of delhi": "Delhi",                  "chandigarh": "Chandigarh",
#     "jammu & kashmir": "Jammu & Kashmir",     "jammu and kashmir": "Jammu & Kashmir",
#     "ladakh": "Ladakh",                       "lakshadweep": "Lakshadweep",
#     "puducherry": "Puducherry",               "pondicherry": "Puducherry",
#     "dadra and nagar haveli": "Dadra & Nagar Haveli",
#     "dadra & nagar haveli": "Dadra & Nagar Haveli",
#     "daman and diu": "Daman & Diu",           "daman & diu": "Daman & Diu",
#     "andhra pradesh": "Andhra Pradesh",
# }

# def norm_state(s: str) -> str:
#     return STATE_NORM.get(s.lower().strip(), s.strip())

# # ── Data loaders ──────────────────────────────────────────────────────────────
# def load_india_scores(category: str, year: int) -> dict:
#     if not NCRB_INDIA.exists():
#         logger.error(f"India NCRB CSV not found: {NCRB_INDIA}")
#         return {}
#     df = pd.read_csv(NCRB_INDIA)
#     df.columns = df.columns.str.strip()
#     crime_head = CRIME_CATEGORIES.get(category, "")
#     filt = df[(df["Crime_Head"].str.strip() == crime_head) & (df["Year"] == year)]
#     if filt.empty:
#         filt = df[df["Crime_Head"].str.strip() == crime_head]
#     if filt.empty:
#         return {}
#     scores = dict(zip(filt["State_UT"].str.strip(), filt["Crime_Rate"]))
#     mx = max(scores.values()) or 1
#     return {k: round((v / mx) * 100, 2) for k, v in scores.items()}

# def load_tn_scores(category: str, year: int) -> dict:
#     """Returns {UPPERCASE_DISTRICT: score_0_to_100}"""
#     if not NCRB_TN.exists():
#         logger.error(f"TN district CSV not found: {NCRB_TN}")
#         return {}
#     df = pd.read_csv(NCRB_TN)
#     df.columns = df.columns.str.strip()
#     crime_head = CRIME_CATEGORIES.get(category, "")
#     filt = df[(df["Crime_Head"].str.strip() == crime_head) & (df["Year"] == year)]
#     if filt.empty:
#         filt = df[df["Crime_Head"].str.strip() == crime_head]
#     if filt.empty:
#         return {}
#     # District column is already UPPERCASE — keep as-is for matching
#     scores = dict(zip(filt["District"].str.strip().str.upper(), filt["Crime_Rate"]))
#     mx = max(scores.values()) or 1
#     return {k: round((v / mx) * 100, 2) for k, v in scores.items()}

# # ── Temporal decay ────────────────────────────────────────────────────────────
# def temporal_decay(ts: datetime, now: datetime = None, lam: float = 0.1) -> float:
#     now  = now or datetime.utcnow()
#     days = max(0, (now - ts).total_seconds() / 86400)
#     return math.exp(-lam * days)

# def check_k_anonymity(db: Session, incident_type: str, state: str,
#                       k: int = 1, window_hours: int = 720) -> bool:
#     cutoff = datetime.utcnow() - timedelta(hours=window_hours)
#     count  = db.execute(
#         text("SELECT COUNT(*) FROM incident_reports WHERE incident_type=:t AND state=:s AND created_at>=:c"),
#         {"t": incident_type, "s": state, "c": cutoff}
#     ).scalar()
#     return count >= k

# # ── GeoJSON builder ───────────────────────────────────────────────────────────
# def build_safemap_geojson(category: str = "domestic_violence",
#                           year: int = 2023, db: Session = None) -> dict:
#     if not GEOJSON_FILE.exists():
#         logger.error(f"GeoJSON not found: {GEOJSON_FILE}")
#         return {"type": "FeatureCollection", "features": []}

#     # Read GeoJSON with plain json to avoid geopandas/GDAL dependency issues
#     try:
#         with open(GEOJSON_FILE, encoding="utf-8") as f:
#             raw = json.load(f)
#     except Exception as e:
#         logger.error(f"GeoJSON read failed: {e}")
#         return {"type": "FeatureCollection", "features": []}

#     india_scores = load_india_scores(category, year)
#     tn_scores    = load_tn_scores(category, year)
#     logger.info(f"TN scores loaded: {len(tn_scores)} districts, sample: {list(tn_scores.items())[:3]}")

#     # Community counts
#     community_state:    dict = {}
#     community_district: dict = {}
#     if db:
#         try:
#             crime_head = CRIME_CATEGORIES.get(category, category)
#             rows = db.execute(
#                 text("SELECT state, district, created_at FROM incident_reports WHERE incident_type=:t AND is_visible=true"),
#                 {"t": crime_head}
#             ).fetchall()
#             now = datetime.utcnow()
#             for r in rows:
#                 w = temporal_decay(r.created_at, now)
#                 community_state[r.state] = community_state.get(r.state, 0) + w
#                 if r.district:
#                     community_district[r.district.upper()] = community_district.get(r.district.upper(), 0) + w
#         except Exception as e:
#             logger.warning(f"Community reports: {e}")

#     features     = []
#     seen_states  = {}  # for dissolving non-TN districts into states

#     for feat in raw.get("features", []):
#         props    = feat.get("properties", {})
#         geometry = feat.get("geometry")
#         if not geometry:
#             continue

#         state_raw = str(props.get("state", "")).strip()
#         district  = str(props.get("district", "")).strip().upper()

#         if state_raw.lower() == "tamil nadu":
#             # ── Tamil Nadu: district-level ────────────────────────────────
#             ncrb_score  = tn_scores.get(district, 0.0)
#             comm_score  = min(community_district.get(district, 0) * 10, 100)
#             fused       = round(0.7 * ncrb_score + 0.3 * comm_score, 2)
#             risk        = "High" if fused >= 65 else "Medium" if fused >= 35 else "Low"
#             features.append({
#                 "type": "Feature",
#                 "properties": {
#                     "state":           "Tamil Nadu",
#                     "district":        district,
#                     "label":           district.title(),  # Title case for display
#                     "crime_score":     fused,
#                     "ncrb_score":      ncrb_score,
#                     "community_score": round(comm_score, 2),
#                     "risk_level":      risk,
#                     "category":        category,
#                     "year":            year,
#                     "is_district":     True,
#                 },
#                 "geometry": geometry,
#             })
#         else:
#             # ── Other states: collect district geometries, dissolve later ─
#             state_name = norm_state(state_raw)
#             if state_name not in seen_states:
#                 seen_states[state_name] = []
#             seen_states[state_name].append(geometry)

#     # Add one feature per non-TN state (use first district polygon as proxy)
#     # This avoids geopandas dissolve entirely
#     for state_name, geoms in seen_states.items():
#         ncrb_score  = india_scores.get(state_name, 0.0)
#         comm_score  = min(community_state.get(state_name, 0) * 5, 100)
#         fused       = round(0.7 * ncrb_score + 0.3 * comm_score, 2)
#         risk        = "High" if fused >= 65 else "Medium" if fused >= 35 else "Low"

#         # Merge all district polygons into a GeometryCollection for the state
#         if len(geoms) == 1:
#             merged_geom = geoms[0]
#         else:
#             # Use geopandas only for merging if available, else use all polygons
#             try:
#                 from shapely.ops import unary_union
#                 from shapely.geometry import shape, mapping
#                 shapes  = [shape(g) for g in geoms]
#                 merged  = unary_union(shapes)
#                 merged_geom = json.loads(merged.__geo_interface__.__repr__()) if hasattr(merged, '__geo_interface__') else mapping(merged)
#             except Exception:
#                 # Fallback: just use first district polygon
#                 merged_geom = geoms[0]

#         features.append({
#             "type": "Feature",
#             "properties": {
#                 "state":           state_name,
#                 "district":        "",
#                 "label":           state_name,
#                 "crime_score":     fused,
#                 "ncrb_score":      ncrb_score,
#                 "community_score": round(comm_score, 2),
#                 "risk_level":      risk,
#                 "category":        category,
#                 "year":            year,
#                 "is_district":     False,
#             },
#             "geometry": merged_geom,
#         })

#     tn_count    = sum(1 for f in features if f["properties"]["is_district"])
#     state_count = len(features) - tn_count
#     logger.info(f"GeoJSON built: {tn_count} TN districts + {state_count} other states")
#     return {"type": "FeatureCollection", "features": features}

# # ── Live pins ─────────────────────────────────────────────────────────────────
# TN_DISTRICT_COORDS = {
#     "CHENNAI": [13.0827, 80.2707],       "COIMBATORE": [11.0168, 76.9558],
#     "MADURAI": [9.9252, 78.1198],        "TIRUCHIRAPPALLI": [10.7905, 78.7047],
#     "SALEM": [11.6643, 78.1460],         "TIRUNELVELI": [8.7139, 77.7567],
#     "TIRUPPUR": [11.1085, 77.3411],      "ERODE": [11.3410, 77.7172],
#     "VELLORE": [12.9165, 79.1325],       "THOOTHUKUDI": [8.7642, 78.1348],
#     "DINDIGUL": [10.3624, 77.9695],      "THANJAVUR": [10.7870, 79.1378],
#     "RANIPET": [12.9229, 79.3319],       "SIVAGANGA": [9.8473, 78.4806],
#     "VIRUDHUNAGAR": [9.5850, 77.9624],   "NAGAPATTINAM": [10.7631, 79.8426],
#     "KARUR": [10.9601, 78.0766],         "NAMAKKAL": [11.2192, 78.1676],
#     "CUDDALORE": [11.7480, 79.7714],     "VILUPPURAM": [11.9401, 79.4934],
#     "KANCHIPURAM": [12.8185, 79.6947],   "CHENGALPATTU": [12.6921, 79.9764],
#     "THIRUVALLUR": [13.1432, 79.9071],   "TIRUVANNAMALAI": [12.2253, 79.0747],
#     "DHARMAPURI": [12.1211, 78.1582],    "KRISHNAGIRI": [12.5186, 78.2137],
#     "THIRUVARUR": [10.7719, 79.6344],    "PUDUKKOTTAI": [10.3797, 78.8207],
#     "RAMANATHAPURAM": [9.3762, 78.8309], "TENKASI": [8.9594, 77.3150],
#     "ARIYALUR": [11.1436, 79.0747],      "PERAMBALUR": [11.2342, 78.8814],
#     "THE NILGIRIS": [11.4916, 76.7337],  "THENI": [10.0104, 77.4770],
#     "KALLAKKURICHI": [11.7373, 78.9621], "TIRUPATHUR": [12.4959, 78.5735],
#     "MAYILADUTHURAI": [11.1037, 79.6516],"KANNIYAKUMARI": [8.0883, 77.5385],
# }

# STATE_CENTROIDS = {
#     "Andhra Pradesh": [15.9129, 79.7400],  "Arunachal Pradesh": [28.2180, 94.7278],
#     "Assam": [26.2006, 92.9376],           "Bihar": [25.0961, 85.3131],
#     "Chhattisgarh": [21.2787, 81.8661],    "Goa": [15.2993, 74.1240],
#     "Gujarat": [22.2587, 71.1924],         "Haryana": [29.0588, 76.0856],
#     "Himachal Pradesh": [31.1048, 77.1734],"Jharkhand": [23.6102, 85.2799],
#     "Karnataka": [15.3173, 75.7139],       "Kerala": [10.8505, 76.2711],
#     "Madhya Pradesh": [22.9734, 78.6569],  "Maharashtra": [19.7515, 75.7139],
#     "Manipur": [24.6637, 93.9063],         "Meghalaya": [25.4670, 91.3662],
#     "Mizoram": [23.1645, 92.9376],         "Nagaland": [26.1584, 94.5624],
#     "Odisha": [20.9517, 85.0985],          "Punjab": [31.1471, 75.3412],
#     "Rajasthan": [27.0238, 74.2179],       "Sikkim": [27.5330, 88.5122],
#     "Tamil Nadu": [11.1271, 78.6569],      "Telangana": [18.1124, 79.0193],
#     "Tripura": [23.9408, 91.9882],         "Uttar Pradesh": [26.8467, 80.9462],
#     "Uttarakhand": [30.0668, 79.0193],     "West Bengal": [22.9868, 87.8550],
#     "Delhi": [28.7041, 77.1025],           "Jammu & Kashmir": [33.7782, 76.5762],
#     "Chandigarh": [30.7333, 76.7794],      "Puducherry": [11.9416, 79.8083],
#     "Andaman & Nicobar Islands": [11.7401, 92.6586],
# }

# def get_live_pins(db: Session, category: str = None) -> list:
#     try:
#         q = ("SELECT incident_type, state, district, city, lat, lng, created_at "
#              "FROM incident_reports WHERE is_visible = true")
#         p: dict = {}
#         if category:
#             q += " AND incident_type = :t"
#             p["t"] = CRIME_CATEGORIES.get(category, category)
#         q += " ORDER BY created_at DESC LIMIT 500"
#         rows = db.execute(text(q), p).fetchall()
#         pins = []
#         for r in rows:
#             lat, lng = r.lat, r.lng
#             if not lat or not lng:
#                 d = (r.district or "").upper()
#                 if d and d in TN_DISTRICT_COORDS:
#                     c = TN_DISTRICT_COORDS[d]
#                     lat = c[0] + (hash(r.city) % 50) / 2000
#                     lng = c[1] + (hash(r.city) % 50) / 2000
#                 elif r.state in STATE_CENTROIDS:
#                     c = STATE_CENTROIDS[r.state]
#                     lat = c[0] + (hash(r.city) % 100) / 500
#                     lng = c[1] + (hash(r.city) % 100) / 500
#             if lat and lng:
#                 pins.append({
#                     "type":      r.incident_type,
#                     "state":     r.state,
#                     "district":  (r.district or "").title(),
#                     "city":      r.city,
#                     "lat":       lat,
#                     "lng":       lng,
#                     "timestamp": r.created_at.isoformat(),
#                 })
#         return pins
#     except Exception as e:
#         logger.warning(f"Pins load failed: {e}")
#         return []




"""
safemap.py — Aadhira SafeMap backend (final fixed version)
----------------------------------------------------------
* Tamil Nadu  → 38 district-level polygons
* Other states → full state polygon (all districts merged with shapely)
* No geopandas/GDAL/pyogrio needed — uses plain json + shapely only
* Report pins visible immediately (is_visible=True on insert)
"""

import json, math
from datetime import datetime, timedelta
from pathlib import Path
from typing import Union

import pandas as pd
from shapely.geometry import shape, mapping
from shapely.ops import unary_union
from sqlalchemy import (Boolean, Column, DateTime, Float, Integer,
                        String, create_engine, text)
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from config import settings
from utils.logger import logger

import os

# ── Database ──────────────────────────────────────────────────────────────────
DATABASE_URL = getattr(settings, "database_url", "") or os.getenv("DATABASE_URL") or "sqlite:///./safemap.db"
engine       = create_engine(DATABASE_URL, echo=False)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

class Base(DeclarativeBase): pass

class IncidentReport(Base):
    __tablename__ = "incident_reports"
    id            = Column(Integer, primary_key=True, index=True)
    incident_type = Column(String(100), nullable=False)
    state         = Column(String(100), nullable=False)
    district      = Column(String(100), nullable=True)
    city          = Column(String(100), nullable=False)
    lat           = Column(Float,   nullable=True)
    lng           = Column(Float,   nullable=True)
    timestamp     = Column(DateTime, nullable=False, default=datetime.utcnow)
    is_visible    = Column(Boolean,  default=False)
    created_at    = Column(DateTime, default=datetime.utcnow)

def init_db():
    try:
        Base.metadata.create_all(bind=engine)
        logger.info("SafeMap DB tables initialised")
    except Exception as e:
        logger.error(f"DB init failed: {e}")

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# ── Paths ─────────────────────────────────────────────────────────────────────
BASE_DIR     = Path(__file__).resolve().parent
NCRB_INDIA   = BASE_DIR / "dataset" / "ncrb" / "ncrb_crimes_against_women.csv"
NCRB_TN      = BASE_DIR / "dataset" / "ncrb" / "tn_district_crimes.csv"
GEOJSON_FILE = BASE_DIR / "dataset" / "geojson" / "INDIA_DISTRICTS.geojson"

CRIME_CATEGORIES = {
    "domestic_violence": "Cruelty by Husband or his Relatives",
    "rape":              "Rape",
    "kidnapping":        "Kidnapping and Abduction of Women",
    "dowry":             "Dowry Deaths",
    "assault":           "Assault on Women with Intent to Outrage her Modesty",
    "cybercrime":        "Cyber Crime Against Women",
    "stalking":          "Stalking",
    "harassment":        "Sexual Harassment at Workplace (PoSH)",
}

STATE_NORM = {
    "andaman & nicobar islands":   "Andaman & Nicobar Islands",
    "andaman and nicobar islands": "Andaman & Nicobar Islands",
    "arunachal pradesh":           "Arunachal Pradesh",
    "assam": "Assam", "bihar": "Bihar", "chhattisgarh": "Chhattisgarh",
    "goa": "Goa", "gujarat": "Gujarat", "haryana": "Haryana",
    "himachal pradesh": "Himachal Pradesh", "jharkhand": "Jharkhand",
    "karnataka": "Karnataka", "kerala": "Kerala",
    "madhya pradesh": "Madhya Pradesh", "maharashtra": "Maharashtra",
    "manipur": "Manipur", "meghalaya": "Meghalaya", "mizoram": "Mizoram",
    "nagaland": "Nagaland", "odisha": "Odisha", "punjab": "Punjab",
    "rajasthan": "Rajasthan", "sikkim": "Sikkim", "tamil nadu": "Tamil Nadu",
    "telangana": "Telangana", "tripura": "Tripura",
    "uttar pradesh": "Uttar Pradesh", "uttarakhand": "Uttarakhand",
    "west bengal": "West Bengal", "delhi": "Delhi", "nct of delhi": "Delhi",
    "chandigarh": "Chandigarh", "jammu & kashmir": "Jammu & Kashmir",
    "jammu and kashmir": "Jammu & Kashmir", "ladakh": "Ladakh",
    "lakshadweep": "Lakshadweep", "puducherry": "Puducherry",
    "pondicherry": "Puducherry",
    "dadra and nagar haveli": "Dadra & Nagar Haveli",
    "dadra & nagar haveli": "Dadra & Nagar Haveli",
    "daman and diu": "Daman & Diu", "daman & diu": "Daman & Diu",
    "andhra pradesh": "Andhra Pradesh",
}

def norm_state(s: str) -> str:
    return STATE_NORM.get(s.lower().strip(), s.strip())

# ── NCRB data loaders ─────────────────────────────────────────────────────────
def _scores_from_df(df: pd.DataFrame, key_col: str,
                    crime_head: str, year: int) -> dict:
    filt = df[(df["Crime_Head"].str.strip() == crime_head) & (df["Year"] == year)]
    if filt.empty:
        filt = df[df["Crime_Head"].str.strip() == crime_head]
    if filt.empty:
        return {}
    scores = dict(zip(filt[key_col].str.strip(), filt["Crime_Rate"]))
    mx = max(scores.values()) or 1
    return {k: round((v / mx) * 100, 2) for k, v in scores.items()}

def load_india_scores(category: str, year: int) -> dict:
    if not NCRB_INDIA.exists():
        return {}
    df = pd.read_csv(NCRB_INDIA)
    df.columns = df.columns.str.strip()
    return _scores_from_df(df, "State_UT", CRIME_CATEGORIES.get(category, ""), year)

def load_tn_scores(category: str, year: int) -> dict:
    """Returns {UPPERCASE_DISTRICT_NAME: score 0-100}"""
    if not NCRB_TN.exists():
        return {}
    df = pd.read_csv(NCRB_TN)
    df.columns = df.columns.str.strip()
    df["District"] = df["District"].str.strip().str.upper()
    return _scores_from_df(df, "District", CRIME_CATEGORIES.get(category, ""), year)

def temporal_decay(ts: Union[datetime, str], now: datetime = None, lam: float = 0.1) -> float:
    now = now or datetime.utcnow()
    if isinstance(ts, str):
        try:
            ts = datetime.fromisoformat(ts)
        except Exception:
            return 1.0
    days = max(0, (now - ts).total_seconds() / 86400)
    return math.exp(-lam * days)

def check_k_anonymity(db: Session, incident_type: str, state: str,
                      k: int = 1, window_hours: int = 720) -> bool:
    cutoff = datetime.utcnow() - timedelta(hours=window_hours)
    count  = db.execute(
        text("SELECT COUNT(*) FROM incident_reports "
             "WHERE incident_type=:t AND state=:s AND created_at>=:c"),
        {"t": incident_type, "s": state, "c": cutoff}
    ).scalar()
    return count >= k

# ── GeoJSON builder ───────────────────────────────────────────────────────────
def build_safemap_geojson(category: str = "domestic_violence",
                          year: int = 2023,
                          db: Session = None) -> dict:
    if not GEOJSON_FILE.exists():
        logger.error(f"GeoJSON not found: {GEOJSON_FILE}")
        return {"type": "FeatureCollection", "features": []}

    try:
        with open(GEOJSON_FILE, encoding="utf-8") as f:
            raw = json.load(f)
    except Exception as e:
        logger.error(f"GeoJSON read failed: {e}")
        return {"type": "FeatureCollection", "features": []}

    india_scores = load_india_scores(category, year)
    tn_scores    = load_tn_scores(category, year)
    logger.info(f"Scores loaded — India states: {len(india_scores)}, TN districts: {len(tn_scores)}")

    # Community counts
    community_state:    dict = {}
    community_district: dict = {}
    if db:
        try:
            crime_head = CRIME_CATEGORIES.get(category, category)
            rows = db.execute(
                text("SELECT state, district, created_at FROM incident_reports "
                     "WHERE incident_type=:t AND is_visible=true"),
                {"t": crime_head}
            ).fetchall()
            now = datetime.utcnow()
            for r in rows:
                w = temporal_decay(r.created_at, now)
                community_state[r.state] = community_state.get(r.state, 0) + w
                if r.district:
                    key = r.district.upper()
                    community_district[key] = community_district.get(key, 0) + w
        except Exception as e:
            logger.warning(f"Community reports: {e}")

    # Collect all raw geometries grouped by state
    tn_features:   list = []         # individual district features
    state_shapes:  dict = {}         # state_name -> list of shapely shapes

    for feat in raw.get("features", []):
        props    = feat.get("properties", {})
        geometry = feat.get("geometry")
        if not geometry:
            continue

        state_raw = str(props.get("state", "")).strip()
        district  = str(props.get("district", "")).strip().upper()

        if state_raw.lower() == "tamil nadu":
            # ── TN: keep each district as its own feature ─────────────────
            ncrb_score  = tn_scores.get(district, 0.0)
            comm_score  = min(community_district.get(district, 0) * 10, 100)
            fused       = round(0.7 * ncrb_score + 0.3 * comm_score, 2)
            risk        = "High" if fused >= 65 else "Medium" if fused >= 35 else "Low"
            tn_features.append({
                "type": "Feature",
                "properties": {
                    "state":           "Tamil Nadu",
                    "district":        district,
                    "label":           district.title(),
                    "crime_score":     fused,
                    "ncrb_score":      ncrb_score,
                    "community_score": round(comm_score, 2),
                    "risk_level":      risk,
                    "category":        category,
                    "year":            year,
                    "is_district":     True,
                },
                "geometry": geometry,
            })
        else:
            # ── Other states: accumulate shapely shapes for merging ────────
            state_name = norm_state(state_raw)
            try:
                shp = shape(geometry)
                if not shp.is_valid:
                    shp = shp.buffer(0)   # repair invalid geometry
                if state_name not in state_shapes:
                    state_shapes[state_name] = []
                state_shapes[state_name].append(shp)
            except Exception as e:
                logger.warning(f"Skipping bad geometry for {state_raw}: {e}")

    # ── Merge all districts per state using shapely unary_union ──────────────
    state_features: list = []
    for state_name, shapes in state_shapes.items():
        try:
            if len(shapes) == 1:
                merged = shapes[0]
            else:
                merged = unary_union(shapes)    # ← FULL state polygon
            geom_dict = mapping(merged)
        except Exception as e:
            logger.warning(f"Could not merge {state_name}: {e}")
            continue

        ncrb_score  = india_scores.get(state_name, 0.0)
        comm_score  = min(community_state.get(state_name, 0) * 5, 100)
        fused       = round(0.7 * ncrb_score + 0.3 * comm_score, 2)
        risk        = "High" if fused >= 65 else "Medium" if fused >= 35 else "Low"

        state_features.append({
            "type": "Feature",
            "properties": {
                "state":           state_name,
                "district":        "",
                "label":           state_name,
                "crime_score":     fused,
                "ncrb_score":      ncrb_score,
                "community_score": round(comm_score, 2),
                "risk_level":      risk,
                "category":        category,
                "year":            year,
                "is_district":     False,
            },
            "geometry": geom_dict,
        })

    all_features = tn_features + state_features
    logger.info(f"GeoJSON: {len(tn_features)} TN districts + {len(state_features)} states = {len(all_features)} total features")
    return {"type": "FeatureCollection", "features": all_features}

# ── Live pins ─────────────────────────────────────────────────────────────────
TN_DISTRICT_COORDS = {
    "CHENNAI": [13.0827, 80.2707],       "COIMBATORE": [11.0168, 76.9558],
    "MADURAI": [9.9252, 78.1198],        "TIRUCHIRAPPALLI": [10.7905, 78.7047],
    "SALEM": [11.6643, 78.1460],         "TIRUNELVELI": [8.7139, 77.7567],
    "TIRUPPUR": [11.1085, 77.3411],      "ERODE": [11.3410, 77.7172],
    "VELLORE": [12.9165, 79.1325],       "THOOTHUKUDI": [8.7642, 78.1348],
    "DINDIGUL": [10.3624, 77.9695],      "THANJAVUR": [10.7870, 79.1378],
    "RANIPET": [12.9229, 79.3319],       "SIVAGANGA": [9.8473, 78.4806],
    "VIRUDHUNAGAR": [9.5850, 77.9624],   "NAGAPATTINAM": [10.7631, 79.8426],
    "KARUR": [10.9601, 78.0766],         "NAMAKKAL": [11.2192, 78.1676],
    "CUDDALORE": [11.7480, 79.7714],     "VILUPPURAM": [11.9401, 79.4934],
    "KANCHIPURAM": [12.8185, 79.6947],   "CHENGALPATTU": [12.6921, 79.9764],
    "THIRUVALLUR": [13.1432, 79.9071],   "TIRUVANNAMALAI": [12.2253, 79.0747],
    "DHARMAPURI": [12.1211, 78.1582],    "KRISHNAGIRI": [12.5186, 78.2137],
    "THIRUVARUR": [10.7719, 79.6344],    "PUDUKKOTTAI": [10.3797, 78.8207],
    "RAMANATHAPURAM": [9.3762, 78.8309], "TENKASI": [8.9594, 77.3150],
    "ARIYALUR": [11.1436, 79.0747],      "PERAMBALUR": [11.2342, 78.8814],
    "THE NILGIRIS": [11.4916, 76.7337],  "THENI": [10.0104, 77.4770],
    "KALLAKKURICHI": [11.7373, 78.9621], "TIRUPATHUR": [12.4959, 78.5735],
    "MAYILADUTHURAI": [11.1037, 79.6516],"KANNIYAKUMARI": [8.0883, 77.5385],
}

STATE_CENTROIDS = {
    "Andhra Pradesh": [15.9129, 79.7400],  "Arunachal Pradesh": [28.2180, 94.7278],
    "Assam": [26.2006, 92.9376],           "Bihar": [25.0961, 85.3131],
    "Chhattisgarh": [21.2787, 81.8661],    "Goa": [15.2993, 74.1240],
    "Gujarat": [22.2587, 71.1924],         "Haryana": [29.0588, 76.0856],
    "Himachal Pradesh": [31.1048, 77.1734],"Jharkhand": [23.6102, 85.2799],
    "Karnataka": [15.3173, 75.7139],       "Kerala": [10.8505, 76.2711],
    "Madhya Pradesh": [22.9734, 78.6569],  "Maharashtra": [19.7515, 75.7139],
    "Manipur": [24.6637, 93.9063],         "Meghalaya": [25.4670, 91.3662],
    "Mizoram": [23.1645, 92.9376],         "Nagaland": [26.1584, 94.5624],
    "Odisha": [20.9517, 85.0985],          "Punjab": [31.1471, 75.3412],
    "Rajasthan": [27.0238, 74.2179],       "Sikkim": [27.5330, 88.5122],
    "Tamil Nadu": [11.1271, 78.6569],      "Telangana": [18.1124, 79.0193],
    "Tripura": [23.9408, 91.9882],         "Uttar Pradesh": [26.8467, 80.9462],
    "Uttarakhand": [30.0668, 79.0193],     "West Bengal": [22.9868, 87.8550],
    "Delhi": [28.7041, 77.1025],           "Jammu & Kashmir": [33.7782, 76.5762],
    "Chandigarh": [30.7333, 76.7794],      "Puducherry": [11.9416, 79.8083],
    "Andaman & Nicobar Islands": [11.7401, 92.6586],
}

def get_live_pins(db: Session, category: str = None) -> list:
    try:
        q = ("SELECT incident_type, state, district, city, lat, lng, created_at "
             "FROM incident_reports WHERE is_visible = true")
        p: dict = {}
        if category:
            q += " AND incident_type = :t"
            p["t"] = CRIME_CATEGORIES.get(category, category)
        q += " ORDER BY created_at DESC LIMIT 500"
        rows = db.execute(text(q), p).fetchall()
        pins = []
        for r in rows:
            lat, lng = r.lat, r.lng
            if not lat or not lng:
                d = (r.district or "").upper()
                if d and d in TN_DISTRICT_COORDS:
                    c   = TN_DISTRICT_COORDS[d]
                    lat = c[0] + (hash(r.city) % 50) / 2000
                    lng = c[1] + (hash(r.city) % 50) / 2000
                elif r.state in STATE_CENTROIDS:
                    c   = STATE_CENTROIDS[r.state]
                    lat = c[0] + (hash(r.city) % 100) / 500
                    lng = c[1] + (hash(r.city) % 100) / 500
            if lat and lng:
                pins.append({
                    "type":      r.incident_type,
                    "state":     r.state,
                    "district":  (r.district or "").title(),
                    "city":      r.city,
                    "lat":       lat,
                    "lng":       lng,
                    "timestamp": r.created_at.isoformat() if hasattr(r.created_at, "isoformat") else str(r.created_at),
                })
        return pins
    except Exception as e:
        logger.warning(f"Pins load failed: {e}")
        return []