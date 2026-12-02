// // import { useEffect, useState, useRef } from "react";
// // import { MapContainer, TileLayer, GeoJSON, CircleMarker, Popup, useMap } from "react-leaflet";
// // import "leaflet/dist/leaflet.css";

// // interface GeoFeatureProps {
// //   state: string;
// //   crime_score: number;
// //   ncrb_score: number;
// //   community_score: number;
// //   risk_level: "High" | "Medium" | "Low";
// //   category: string;
// //   year: number;
// // }

// // interface GeoData {
// //   type: string;
// //   features: Array<{ type: string; properties: GeoFeatureProps; geometry: object }>;
// // }

// // interface Pin {
// //   type: string; state: string; city: string;
// //   lat: number;  lng: number;   timestamp: string;
// // }

// // interface Category { key: string; label: string; }

// // interface ReportForm { incident_type: string; state: string; city: string; }

// // // Colour scale
// // function scoreColor(score: number) {
// //   if (score >= 65) return "#DC2626";
// //   if (score >= 35) return "#F59E0B";
// //   return "#16A34A";
// // }
// // function scoreOpacity(score: number) { return 0.25 + (score / 100) * 0.55; }

// // // Auto-fit India bounds
// // function FitIndia() {
// //   const map = useMap();
// //   useEffect(() => { map.fitBounds([[6.5, 68.0], [37.5, 97.5]]); }, [map]);
// //   return null;
// // }

// // const API = "http://localhost:8000";

// // export default function SafeMapPanel() {
// //   const [geoData,       setGeoData]      = useState<GeoData | null>(null);
// //   const [pins,          setPins]         = useState<Pin[]>([]);
// //   const [categories,    setCategories]   = useState<Category[]>([]);
// //   const [activeCategory,setCategory]     = useState("domestic_violence");
// //   const [activeYear,    setYear]         = useState(2023);
// //   const [loading,       setLoading]      = useState(false);
// //   const [showReport,    setShowReport]   = useState(false);
// //   const [form,          setForm]         = useState<ReportForm>({ incident_type: "", state: "", city: "" });
// //   const [reportMsg,     setReportMsg]    = useState<string | null>(null);
// //   const [submitting,    setSubmitting]   = useState(false);
// //   const [hovered,       setHovered]      = useState<GeoFeatureProps | null>(null);
// //   const geoRef = useRef<any>(null);

// //   // Load categories once on mount
// //   useEffect(() => {
// //     fetch(`${API}/api/safemap/categories`)
// //       .then(r => r.json())
// //       .then(d => { if (d.categories) setCategories(d.categories); })
// //       .catch(e => console.error("Categories fetch failed:", e));
// //   }, []);

// //   // Load map data when category / year changes
// //   useEffect(() => {
// //     setLoading(true);
// //     Promise.all([
// //       fetch(`${API}/api/safemap/geojson?category=${activeCategory}&year=${activeYear}`).then(r => r.json()),
// //       fetch(`${API}/api/safemap/pins?category=${activeCategory}`).then(r => r.json()),
// //     ])
// //       .then(([geo, pinsData]) => {
// //         setGeoData(geo);
// //         setPins(pinsData.pins ?? []);
// //       })
// //       .catch(e => console.error("Map data fetch failed:", e))
// //       .finally(() => setLoading(false));
// //   }, [activeCategory, activeYear]);

// //   function styleFeature(feature: any) {
// //     const s = feature?.properties?.crime_score ?? 0;
// //     return { fillColor: scoreColor(s), fillOpacity: scoreOpacity(s), color: "#fff", weight: 0.8 };
// //   }

// //   function onEachFeature(feature: any, layer: any) {
// //     layer.on({
// //       mouseover(e: any) {
// //         e.target.setStyle({ weight: 2.5, color: "#1E3A6E", fillOpacity: 0.9 });
// //         setHovered(feature.properties);
// //       },
// //       mouseout(e: any) {
// //         geoRef.current?.resetStyle(e.target);
// //         setHovered(null);
// //       },
// //     });
// //   }

// //   async function handleSubmit(e: React.FormEvent) {
// //     e.preventDefault();
// //     if (!form.incident_type || !form.state || !form.city) return;
// //     setSubmitting(true);
// //     setReportMsg(null);
// //     try {
// //       const res  = await fetch(`${API}/api/safemap/report`, {
// //         method: "POST",
// //         headers: { "Content-Type": "application/json" },
// //         body: JSON.stringify(form),
// //       });
// //       const data = await res.json();
// //       setReportMsg(data.message);
// //       setForm({ incident_type: "", state: "", city: "" });
// //       // refresh pins
// //       fetch(`${API}/api/safemap/pins?category=${activeCategory}`)
// //         .then(r => r.json()).then(d => setPins(d.pins ?? []));
// //     } catch {
// //       setReportMsg("Something went wrong. Please try again.");
// //     } finally {
// //       setSubmitting(false);
// //     }
// //   }

// //   const stats = geoData ? {
// //     high:   geoData.features.filter(f => f.properties.risk_level === "High").length,
// //     medium: geoData.features.filter(f => f.properties.risk_level === "Medium").length,
// //     low:    geoData.features.filter(f => f.properties.risk_level === "Low").length,
// //   } : null;

// //   const STATES = [
// //     "Andhra Pradesh","Arunachal Pradesh","Assam","Bihar","Chhattisgarh","Goa",
// //     "Gujarat","Haryana","Himachal Pradesh","Jharkhand","Karnataka","Kerala",
// //     "Madhya Pradesh","Maharashtra","Manipur","Meghalaya","Mizoram","Nagaland",
// //     "Odisha","Punjab","Rajasthan","Sikkim","Tamil Nadu","Telangana","Tripura",
// //     "Uttar Pradesh","Uttarakhand","West Bengal","Delhi","Chandigarh",
// //     "Jammu & Kashmir","Ladakh","Puducherry","Andaman & Nicobar Islands",
// //     "Dadra & Nagar Haveli","Daman & Diu","Lakshadweep",
// //   ];

// //   return (
// //     <div style={{ height: "100%", display: "flex", flexDirection: "column", gap: 12 }}>

// //       {/* Header */}
// //       <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", flexWrap: "wrap", gap: 8 }}>
// //         <div>
// //           <h2 style={{ fontSize: 15, fontWeight: 600, color: "#1E3A6E", margin: 0 }}>SafeMap — Crime Awareness</h2>
// //           <p style={{ fontSize: 12, color: "#6B7280", margin: 0 }}>NCRB data fused with community reports · {activeYear}</p>
// //         </div>
// //         <button onClick={() => setShowReport(!showReport)} style={{
// //           padding: "6px 14px", fontSize: 12, fontWeight: 600,
// //           background: showReport ? "#6B7280" : "#DC2626",
// //           color: "#fff", border: "none", borderRadius: 6, cursor: "pointer",
// //         }}>
// //           {showReport ? "← Back to Map" : "Report Incident"}
// //         </button>
// //       </div>

// //       {!showReport ? (
// //         <>
// //           {/* Category filters */}
// //           <div style={{ display: "flex", gap: 8, flexWrap: "wrap", alignItems: "center" }}>
// //             <span style={{ fontSize: 12, color: "#6B7280", fontWeight: 500 }}>Category:</span>
// //             {categories.length === 0 && (
// //               <span style={{ fontSize: 12, color: "#9CA3AF" }}>Loading categories…</span>
// //             )}
// //             {categories.map(cat => (
// //               <button key={cat.key} onClick={() => setCategory(cat.key)} style={{
// //                 padding: "4px 10px", fontSize: 11, borderRadius: 20,
// //                 border: `1px solid ${activeCategory === cat.key ? "#1E3A6E" : "#D1D5DB"}`,
// //                 background: activeCategory === cat.key ? "#1E3A6E" : "#fff",
// //                 color: activeCategory === cat.key ? "#fff" : "#374151",
// //                 cursor: "pointer", fontWeight: activeCategory === cat.key ? 600 : 400,
// //               }}>
// //                 {cat.key.replace(/_/g, " ")}
// //               </button>
// //             ))}
// //             <div style={{ marginLeft: "auto", display: "flex", gap: 4, alignItems: "center" }}>
// //               <span style={{ fontSize: 12, color: "#6B7280" }}>Year:</span>
// //               <select value={activeYear} onChange={e => setYear(Number(e.target.value))}
// //                 style={{ fontSize: 12, padding: "3px 6px", borderRadius: 6, border: "1px solid #D1D5DB" }}>
// //                 {[2019,2020,2021,2022,2023].map(y => <option key={y} value={y}>{y}</option>)}
// //               </select>
// //             </div>
// //           </div>

// //           {/* Stats */}
// //           {stats && (
// //             <div style={{ display: "flex", gap: 8 }}>
// //               {[
// //                 { label: "High Risk",   count: stats.high,   color: "#DC2626", bg: "#FEF2F2" },
// //                 { label: "Medium Risk", count: stats.medium, color: "#D97706", bg: "#FEF3C7" },
// //                 { label: "Low Risk",    count: stats.low,    color: "#16A34A", bg: "#F0FDF4" },
// //                 { label: "Live Reports",count: pins.length,  color: "#2563EB", bg: "#EFF6FF" },
// //               ].map(s => (
// //                 <div key={s.label} style={{ flex: 1, padding: "8px 10px", borderRadius: 8, background: s.bg, textAlign: "center" }}>
// //                   <div style={{ fontSize: 20, fontWeight: 700, color: s.color }}>{s.count}</div>
// //                   <div style={{ fontSize: 10, color: "#6B7280", marginTop: 2 }}>{s.label}</div>
// //                 </div>
// //               ))}
// //             </div>
// //           )}

// //           {/* Map */}
// //           <div style={{ flex: 1, minHeight: 380, borderRadius: 10, overflow: "hidden", border: "1px solid #E5E7EB", position: "relative" }}>
// //             {loading && (
// //               <div style={{ position: "absolute", inset: 0, zIndex: 1000, display: "flex", alignItems: "center", justifyContent: "center", background: "rgba(255,255,255,0.75)", fontSize: 13, color: "#6B7280" }}>
// //                 Loading map…
// //               </div>
// //             )}
// //             <MapContainer center={[22.5, 82.5]} zoom={4} style={{ height: "100%", width: "100%" }} scrollWheelZoom>
// //               <FitIndia />
// //               <TileLayer
// //                 url="https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png"
// //                 attribution='&copy; <a href="https://carto.com/">CARTO</a>'
// //               />
// //               {geoData && geoData.features.length > 0 && (
// //                 <GeoJSON
// //                   key={`${activeCategory}-${activeYear}`}
// //                   ref={geoRef}
// //                   data={geoData as any}
// //                   style={styleFeature}
// //                   onEachFeature={onEachFeature}
// //                 />
// //               )}
// //               {pins.map((pin, i) => (
// //                 <CircleMarker key={i} center={[pin.lat, pin.lng]} radius={7}
// //                   pathOptions={{ fillColor: "#2563EB", fillOpacity: 0.85, color: "#fff", weight: 1.5 }}>
// //                   <Popup>
// //                     <div style={{ fontSize: 12, minWidth: 150 }}>
// //                       <div style={{ fontWeight: 600, color: "#1E3A6E", marginBottom: 4 }}>Community Report</div>
// //                       <div><b>Type:</b> {pin.type}</div>
// //                       <div><b>City:</b> {pin.city}</div>
// //                       <div><b>State:</b> {pin.state}</div>
// //                       <div style={{ color: "#9CA3AF", fontSize: 11, marginTop: 4 }}>
// //                         {new Date(pin.timestamp).toLocaleDateString("en-IN")}
// //                       </div>
// //                     </div>
// //                   </Popup>
// //                 </CircleMarker>
// //               ))}
// //             </MapContainer>
// //           </div>

// //           {/* Hovered state tooltip */}
// //           {hovered && (
// //             <div style={{ padding: "10px 14px", background: "#F8FAFC", borderRadius: 8, border: "1px solid #E5E7EB", display: "flex", gap: 20, flexWrap: "wrap", fontSize: 12 }}>
// //               <div><b style={{ color: "#1E3A6E" }}>{hovered.state}</b></div>
// //               <div>Risk: <b style={{ color: hovered.risk_level === "High" ? "#DC2626" : hovered.risk_level === "Medium" ? "#D97706" : "#16A34A" }}>{hovered.risk_level}</b></div>
// //               <div>Score: <b>{hovered.crime_score}/100</b></div>
// //               <div>NCRB: <b>{hovered.ncrb_score}</b></div>
// //               <div>Community: <b>{hovered.community_score}</b></div>
// //             </div>
// //           )}

// //           {/* Legend */}
// //           <div style={{ display: "flex", gap: 16, alignItems: "center", fontSize: 11, color: "#6B7280" }}>
// //             <span style={{ fontWeight: 600 }}>Legend:</span>
// //             {[["#DC2626","High risk"],["#F59E0B","Medium risk"],["#16A34A","Low risk"],["#2563EB","Community report"]].map(([c,l]) => (
// //               <div key={l} style={{ display: "flex", alignItems: "center", gap: 5 }}>
// //                 <div style={{ width: 12, height: 12, borderRadius: "50%", background: c }} />{l}
// //               </div>
// //             ))}
// //           </div>
// //         </>
// //       ) : (
// //         /* Report form */
// //         <div style={{ maxWidth: 480 }}>
// //           <div style={{ background: "#F0FDF4", border: "1px solid #86EFAC", borderRadius: 8, padding: "12px 14px", marginBottom: 14, fontSize: 12.5, color: "#166534", display: "flex", gap: 8 }}>
// //             <span>🔒</span>
// //             <span>Your report is completely anonymous. No personal information, IP address, or account is stored.</span>
// //           </div>
// //           <form onSubmit={handleSubmit} style={{ display: "flex", flexDirection: "column", gap: 12 }}>
// //             <div style={{ display: "flex", flexDirection: "column", gap: 5 }}>
// //               <label style={{ fontSize: 13, fontWeight: 500, color: "#374151" }}>Type of incident</label>
// //               <select value={form.incident_type} onChange={e => setForm({ ...form, incident_type: e.target.value })}
// //                 style={{ padding: "8px 10px", borderRadius: 8, border: "1px solid #D1D5DB", fontSize: 13 }} required>
// //                 <option value="">Select type…</option>
// //                 {categories.map(c => <option key={c.key} value={c.label}>{c.label}</option>)}
// //               </select>
// //             </div>
// //             <div style={{ display: "flex", flexDirection: "column", gap: 5 }}>
// //               <label style={{ fontSize: 13, fontWeight: 500, color: "#374151" }}>State</label>
// //               <select value={form.state} onChange={e => setForm({ ...form, state: e.target.value })}
// //                 style={{ padding: "8px 10px", borderRadius: 8, border: "1px solid #D1D5DB", fontSize: 13 }} required>
// //                 <option value="">Select state…</option>
// //                 {STATES.map(s => <option key={s} value={s}>{s}</option>)}
// //               </select>
// //             </div>
// //             <div style={{ display: "flex", flexDirection: "column", gap: 5 }}>
// //               <label style={{ fontSize: 13, fontWeight: 500, color: "#374151" }}>City / District</label>
// //               <input type="text" value={form.city} onChange={e => setForm({ ...form, city: e.target.value })}
// //                 placeholder="e.g. Chennai"
// //                 style={{ padding: "8px 10px", borderRadius: 8, border: "1px solid #D1D5DB", fontSize: 13 }} required />
// //             </div>
// //             <button type="submit" disabled={submitting} style={{
// //               padding: 10, background: "#1E3A6E", color: "#fff", border: "none",
// //               borderRadius: 8, fontSize: 14, fontWeight: 600,
// //               cursor: submitting ? "not-allowed" : "pointer", opacity: submitting ? 0.7 : 1,
// //             }}>
// //               {submitting ? "Submitting…" : "Submit anonymous report"}
// //             </button>
// //             {reportMsg && (
// //               <div style={{ padding: "12px 14px", borderRadius: 8, background: "#F0FDF4", border: "1px solid #86EFAC", fontSize: 13, color: "#166534" }}>
// //                 ✓ {reportMsg}
// //               </div>
// //             )}
// //           </form>
// //         </div>
// //       )}
// //     </div>
// //   );
// // }


// import { useEffect, useState, useRef } from "react";
// import {
//   MapContainer, TileLayer, GeoJSON,
//   CircleMarker, Popup, useMap
// } from "react-leaflet";
// import "leaflet/dist/leaflet.css";

// // ── Types ─────────────────────────────────────────────────────────────────────
// interface FeatProps {
//   state: string; district: string; label: string;
//   crime_score: number; ncrb_score: number; community_score: number;
//   risk_level: "High" | "Medium" | "Low";
//   category: string; year: number; is_district: boolean;
// }
// interface GeoData { type: string; features: Array<{ type: string; properties: FeatProps; geometry: object }>; }
// interface Pin { type: string; state: string; district: string; city: string; lat: number; lng: number; timestamp: string; }
// interface Category { key: string; label: string; }
// interface ReportForm { incident_type: string; state: string; district: string; city: string; }

// // ── Colour helpers ────────────────────────────────────────────────────────────
// function scoreColor(s: number) {
//   if (s >= 65) return "#DC2626";
//   if (s >= 35) return "#F59E0B";
//   if (s > 0)   return "#16A34A";
//   return "#D1D5DB";
// }
// function scoreOpacity(s: number) { return s > 0 ? 0.30 + (s / 100) * 0.55 : 0.15; }

// // ── Fit India on load ─────────────────────────────────────────────────────────
// function FitIndia() {
//   const map = useMap();
//   useEffect(() => { map.fitBounds([[6.5, 68.0], [37.5, 97.5]]); }, [map]);
//   return null;
// }

// // ── Zoom to Tamil Nadu ────────────────────────────────────────────────────────
// function ZoomTN({ trigger }: { trigger: boolean }) {
//   const map = useMap();
//   useEffect(() => {
//     if (trigger) {
//       map.flyTo([11.1271, 78.6569], 7, { duration: 1.2 });
//     }
//   }, [trigger, map]);
//   return null;
// }

// const API = "http://localhost:8000";
// const TN_DISTRICTS = [
//   "Chennai","Coimbatore","Madurai","Tiruchirappalli","Salem","Tirunelveli",
//   "Tiruppur","Erode","Vellore","Thoothukudi","Dindigul","Thanjavur","Ranipet",
//   "Sivaganga","Virudhunagar","Nagapattinam","Karur","Namakkal","Cuddalore",
//   "Villupuram","Kancheepuram","Chengalpattu","Tiruvallur","Tiruvannamalai",
//   "Dharmapuri","Krishnagiri","Tiruvarur","Pudukkottai","Ramanathapuram",
//   "Tenkasi","Ariyalur","Perambalur","Nilgiris","Theni","Kallakurichi",
//   "Tirupattur","Mayiladuthurai","Tiripur",
// ];
// const ALL_STATES = [
//   "Andhra Pradesh","Arunachal Pradesh","Assam","Bihar","Chhattisgarh","Goa",
//   "Gujarat","Haryana","Himachal Pradesh","Jharkhand","Karnataka","Kerala",
//   "Madhya Pradesh","Maharashtra","Manipur","Meghalaya","Mizoram","Nagaland",
//   "Odisha","Punjab","Rajasthan","Sikkim","Tamil Nadu","Telangana","Tripura",
//   "Uttar Pradesh","Uttarakhand","West Bengal","Delhi","Chandigarh",
//   "Jammu & Kashmir","Ladakh","Puducherry","Andaman & Nicobar Islands",
//   "Dadra & Nagar Haveli","Daman & Diu","Lakshadweep",
// ];

// export default function SafeMapPanel() {
//   const [geoData,     setGeoData]    = useState<GeoData | null>(null);
//   const [pins,        setPins]       = useState<Pin[]>([]);
//   const [categories,  setCategories] = useState<Category[]>([]);
//   const [activeCategory, setCategory] = useState("domestic_violence");
//   const [activeYear,  setYear]       = useState(2023);
//   const [loading,     setLoading]    = useState(false);
//   const [showReport,  setShowReport] = useState(false);
//   const [focusTN,     setFocusTN]   = useState(false);
//   const [hovered,     setHovered]   = useState<FeatProps | null>(null);
//   const [form,        setForm]       = useState<ReportForm>({
//     incident_type: "", state: "", district: "", city: ""
//   });
//   const [reportMsg,   setReportMsg]  = useState<string | null>(null);
//   const [submitting,  setSubmitting] = useState(false);
//   const geoRef = useRef<any>(null);

//   // Load categories
//   useEffect(() => {
//     fetch(`${API}/api/safemap/categories`)
//       .then(r => r.json())
//       .then(d => { if (d.categories) setCategories(d.categories); })
//       .catch(e => console.error("Categories:", e));
//   }, []);

//   // Load map data
//   useEffect(() => {
//     setLoading(true);
//     Promise.all([
//       fetch(`${API}/api/safemap/geojson?category=${activeCategory}&year=${activeYear}`).then(r => r.json()),
//       fetch(`${API}/api/safemap/pins?category=${activeCategory}`).then(r => r.json()),
//     ])
//       .then(([geo, pd]) => { setGeoData(geo); setPins(pd.pins ?? []); })
//       .catch(e => console.error("Map data:", e))
//       .finally(() => setLoading(false));
//   }, [activeCategory, activeYear]);

//   function refreshPins() {
//     fetch(`${API}/api/safemap/pins?category=${activeCategory}`)
//       .then(r => r.json()).then(d => setPins(d.pins ?? []));
//   }

//   function styleFeature(feature: any) {
//     const s = feature?.properties?.crime_score ?? 0;
//     const isTN = feature?.properties?.is_district === true;
//     return {
//       fillColor:   scoreColor(s),
//       fillOpacity: scoreOpacity(s),
//       color:       isTN ? "#1E3A6E" : "#ffffff",
//       weight:      isTN ? 1.2 : 0.6,
//     };
//   }

//   function onEachFeature(feature: any, layer: any) {
//     const p = feature.properties as FeatProps;
//     layer.on({
//       mouseover(e: any) {
//         e.target.setStyle({ weight: 2.5, color: "#1E3A6E", fillOpacity: 0.92 });
//         setHovered(p);
//       },
//       mouseout(e: any) {
//         geoRef.current?.resetStyle(e.target);
//         setHovered(null);
//       },
//     });
//   }

//   async function handleSubmit(e: React.FormEvent) {
//     e.preventDefault();
//     if (!form.incident_type || !form.state || !form.city) return;
//     setSubmitting(true); setReportMsg(null);
//     try {
//       const res  = await fetch(`${API}/api/safemap/report`, {
//         method: "POST",
//         headers: { "Content-Type": "application/json" },
//         body: JSON.stringify(form),
//       });
//       const data = await res.json();
//       setReportMsg(data.message);
//       setForm({ incident_type: "", state: "", district: "", city: "" });
//       setTimeout(refreshPins, 1000); // refresh pins after 1s
//     } catch {
//       setReportMsg("Something went wrong. Please try again.");
//     } finally {
//       setSubmitting(false);
//     }
//   }

//   const stats = geoData ? {
//     high:   geoData.features.filter(f => f.properties.risk_level === "High").length,
//     medium: geoData.features.filter(f => f.properties.risk_level === "Medium").length,
//     low:    geoData.features.filter(f => f.properties.risk_level === "Low").length,
//   } : null;

//   const isTNState = form.state === "Tamil Nadu";

//   return (
//     <div style={{ height: "100%", display: "flex", flexDirection: "column", gap: 10 }}>

//       {/* Header */}
//       <div style={{ display:"flex", alignItems:"center", justifyContent:"space-between", flexWrap:"wrap", gap:8 }}>
//         <div>
//           <h2 style={{ fontSize:15, fontWeight:600, color:"#1E3A6E", margin:0 }}>
//             SafeMap — Crime Awareness
//           </h2>
//           <p style={{ fontSize:11.5, color:"#6B7280", margin:0 }}>
//             India: state-level · Tamil Nadu: district-level · {activeYear}
//           </p>
//         </div>
//         <div style={{ display:"flex", gap:8 }}>
//           <button onClick={() => { setFocusTN(false); setTimeout(() => setFocusTN(false), 100); }}
//             style={{ padding:"5px 12px", fontSize:11, borderRadius:6, border:"1px solid #D1D5DB", background:"#fff", cursor:"pointer" }}>
//             🌏 India view
//           </button>
//           <button onClick={() => setFocusTN(true)}
//             style={{ padding:"5px 12px", fontSize:11, borderRadius:6, border:"1px solid #1E3A6E", background:"#EEF2FF", color:"#1E3A6E", cursor:"pointer", fontWeight:600 }}>
//             🔍 Zoom Tamil Nadu
//           </button>
//           <button onClick={() => setShowReport(!showReport)}
//             style={{ padding:"5px 12px", fontSize:11, fontWeight:600, background: showReport ? "#6B7280" : "#DC2626", color:"#fff", border:"none", borderRadius:6, cursor:"pointer" }}>
//             {showReport ? "← Map" : "Report Incident"}
//           </button>
//         </div>
//       </div>

//       {!showReport ? (
//         <>
//           {/* Category filter */}
//           <div style={{ display:"flex", gap:6, flexWrap:"wrap", alignItems:"center" }}>
//             <span style={{ fontSize:11.5, color:"#6B7280", fontWeight:500 }}>Category:</span>
//             {categories.map(cat => (
//               <button key={cat.key} onClick={() => setCategory(cat.key)} style={{
//                 padding:"3px 9px", fontSize:10.5, borderRadius:20,
//                 border:`1px solid ${activeCategory===cat.key ? "#1E3A6E" : "#D1D5DB"}`,
//                 background: activeCategory===cat.key ? "#1E3A6E" : "#fff",
//                 color: activeCategory===cat.key ? "#fff" : "#374151",
//                 cursor:"pointer", fontWeight: activeCategory===cat.key ? 600 : 400,
//               }}>{cat.key.replace(/_/g," ")}</button>
//             ))}
//             <div style={{ marginLeft:"auto", display:"flex", gap:4, alignItems:"center" }}>
//               <span style={{ fontSize:11.5, color:"#6B7280" }}>Year:</span>
//               <select value={activeYear} onChange={e => setYear(Number(e.target.value))}
//                 style={{ fontSize:11.5, padding:"3px 6px", borderRadius:6, border:"1px solid #D1D5DB" }}>
//                 {[2019,2020,2021,2022,2023].map(y => <option key={y} value={y}>{y}</option>)}
//               </select>
//             </div>
//           </div>

//           {/* Stats */}
//           {stats && (
//             <div style={{ display:"flex", gap:8 }}>
//               {[
//                 {label:"High Risk",   count:stats.high,   color:"#DC2626", bg:"#FEF2F2"},
//                 {label:"Medium Risk", count:stats.medium, color:"#D97706", bg:"#FEF3C7"},
//                 {label:"Low Risk",    count:stats.low,    color:"#16A34A", bg:"#F0FDF4"},
//                 {label:"Live Reports",count:pins.length,  color:"#2563EB", bg:"#EFF6FF"},
//               ].map(s => (
//                 <div key={s.label} style={{ flex:1, padding:"7px 8px", borderRadius:8, background:s.bg, textAlign:"center" }}>
//                   <div style={{ fontSize:18, fontWeight:700, color:s.color }}>{s.count}</div>
//                   <div style={{ fontSize:9.5, color:"#6B7280", marginTop:1 }}>{s.label}</div>
//                 </div>
//               ))}
//             </div>
//           )}

//           {/* TN note */}
//           <div style={{ background:"#EEF2FF", borderRadius:6, padding:"6px 10px", fontSize:11, color:"#3730A3" }}>
//             💡 <b>Tamil Nadu</b> is shown at <b>district level</b> — hover over any district to see its crime score.
//             Click <b>"Zoom Tamil Nadu"</b> for a detailed view. All other states show state-level data.
//           </div>

//           {/* Map */}
//           <div style={{ flex:1, minHeight:360, borderRadius:10, overflow:"hidden", border:"1px solid #E5E7EB", position:"relative" }}>
//             {loading && (
//               <div style={{ position:"absolute", inset:0, zIndex:1000, display:"flex", alignItems:"center", justifyContent:"center", background:"rgba(255,255,255,0.8)", fontSize:13, color:"#6B7280" }}>
//                 Loading map data…
//               </div>
//             )}
//             <MapContainer center={[22.5, 82.5]} zoom={4} style={{ height:"100%", width:"100%" }} scrollWheelZoom>
//               <FitIndia />
//               <ZoomTN trigger={focusTN} />
//               <TileLayer
//                 url="https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png"
//                 attribution='&copy; <a href="https://carto.com/">CARTO</a>'
//               />
//               {geoData && geoData.features.length > 0 && (
//                 <GeoJSON
//                   key={`${activeCategory}-${activeYear}`}
//                   ref={geoRef}
//                   data={geoData as any}
//                   style={styleFeature}
//                   onEachFeature={onEachFeature}
//                 />
//               )}
//               {pins.map((pin, i) => (
//                 <CircleMarker key={i} center={[pin.lat, pin.lng]} radius={8}
//                   pathOptions={{ fillColor:"#2563EB", fillOpacity:0.9, color:"#fff", weight:2 }}>
//                   <Popup>
//                     <div style={{ fontSize:12, minWidth:160 }}>
//                       <div style={{ fontWeight:600, color:"#1E3A6E", marginBottom:4 }}>📍 Community Report</div>
//                       <div><b>Type:</b> {pin.type}</div>
//                       {pin.district && <div><b>District:</b> {pin.district}</div>}
//                       <div><b>City:</b> {pin.city}</div>
//                       <div><b>State:</b> {pin.state}</div>
//                       <div style={{ color:"#9CA3AF", fontSize:10.5, marginTop:4 }}>
//                         {new Date(pin.timestamp).toLocaleString("en-IN")}
//                       </div>
//                     </div>
//                   </Popup>
//                 </CircleMarker>
//               ))}
//             </MapContainer>
//           </div>

//           {/* Hovered tooltip */}
//           {hovered && (
//             <div style={{ padding:"9px 14px", background:"#F8FAFC", borderRadius:8, border:"1px solid #E5E7EB", display:"flex", gap:18, flexWrap:"wrap", fontSize:12 }}>
//               <div>
//                 <b style={{ color:"#1E3A6E" }}>
//                   {hovered.is_district ? `${hovered.district}, Tamil Nadu` : hovered.state}
//                 </b>
//                 {hovered.is_district && <span style={{ marginLeft:6, fontSize:10.5, color:"#6B7280", background:"#EEF2FF", padding:"1px 6px", borderRadius:10 }}>district</span>}
//               </div>
//               <div>Risk: <b style={{ color: hovered.risk_level==="High"?"#DC2626":hovered.risk_level==="Medium"?"#D97706":"#16A34A" }}>{hovered.risk_level}</b></div>
//               <div>Score: <b>{hovered.crime_score}/100</b></div>
//               <div>NCRB rate: <b>{hovered.ncrb_score}</b></div>
//               {hovered.community_score > 0 && <div>Community: <b>{hovered.community_score}</b></div>}
//             </div>
//           )}

//           {/* Legend */}
//           <div style={{ display:"flex", gap:14, alignItems:"center", fontSize:11, color:"#6B7280", flexWrap:"wrap" }}>
//             <span style={{ fontWeight:600 }}>Legend:</span>
//             {[["#DC2626","High risk (≥65)"],["#F59E0B","Medium risk (35–65)"],["#16A34A","Low risk (<35)"],["#D1D5DB","No data"],["#2563EB","Community report"]].map(([c,l])=>(
//               <div key={l} style={{ display:"flex", alignItems:"center", gap:4 }}>
//                 <div style={{ width:11, height:11, borderRadius:"50%", background:c }} />{l}
//               </div>
//             ))}
//           </div>
//         </>
//       ) : (
//         /* Anonymous Report Form */
//         <div style={{ maxWidth:500 }}>
//           <div style={{ background:"#F0FDF4", border:"1px solid #86EFAC", borderRadius:8, padding:"12px 14px", marginBottom:14, fontSize:12.5, color:"#166534", display:"flex", gap:8 }}>
//             <span>🔒</span>
//             <span>Your report is completely anonymous. No personal information, IP address, or account is stored. Your pin will appear on the map immediately.</span>
//           </div>

//           <form onSubmit={handleSubmit} style={{ display:"flex", flexDirection:"column", gap:12 }}>
//             <div style={{ display:"flex", flexDirection:"column", gap:5 }}>
//               <label style={{ fontSize:13, fontWeight:500, color:"#374151" }}>Type of incident</label>
//               <select value={form.incident_type} onChange={e => setForm({...form, incident_type: e.target.value})}
//                 style={{ padding:"8px 10px", borderRadius:8, border:"1px solid #D1D5DB", fontSize:13 }} required>
//                 <option value="">Select type…</option>
//                 {categories.map(c => <option key={c.key} value={c.label}>{c.label}</option>)}
//               </select>
//             </div>

//             <div style={{ display:"flex", flexDirection:"column", gap:5 }}>
//               <label style={{ fontSize:13, fontWeight:500, color:"#374151" }}>State</label>
//               <select value={form.state} onChange={e => setForm({...form, state: e.target.value, district:""})}
//                 style={{ padding:"8px 10px", borderRadius:8, border:"1px solid #D1D5DB", fontSize:13 }} required>
//                 <option value="">Select state…</option>
//                 {ALL_STATES.map(s => <option key={s} value={s}>{s}</option>)}
//               </select>
//             </div>

//             {/* Show district selector only for Tamil Nadu */}
//             {isTNState && (
//               <div style={{ display:"flex", flexDirection:"column", gap:5 }}>
//                 <label style={{ fontSize:13, fontWeight:500, color:"#374151" }}>
//                   District <span style={{ color:"#DC2626" }}>*</span>
//                   <span style={{ fontSize:11, fontWeight:400, color:"#6B7280", marginLeft:6 }}>(Tamil Nadu — district-level pinning enabled)</span>
//                 </label>
//                 <select value={form.district} onChange={e => setForm({...form, district: e.target.value})}
//                   style={{ padding:"8px 10px", borderRadius:8, border:"1px solid #1E3A6E", fontSize:13 }} required={isTNState}>
//                   <option value="">Select district…</option>
//                   {TN_DISTRICTS.map(d => <option key={d} value={d}>{d}</option>)}
//                 </select>
//               </div>
//             )}

//             <div style={{ display:"flex", flexDirection:"column", gap:5 }}>
//               <label style={{ fontSize:13, fontWeight:500, color:"#374151" }}>City / Area</label>
//               <input type="text" value={form.city} onChange={e => setForm({...form, city: e.target.value})}
//                 placeholder="e.g. Anna Nagar, T. Nagar, Adyar…"
//                 style={{ padding:"8px 10px", borderRadius:8, border:"1px solid #D1D5DB", fontSize:13 }} required />
//             </div>

//             <button type="submit" disabled={submitting} style={{
//               padding:10, background:"#1E3A6E", color:"#fff", border:"none",
//               borderRadius:8, fontSize:14, fontWeight:600,
//               cursor: submitting ? "not-allowed" : "pointer", opacity: submitting ? 0.7 : 1,
//             }}>
//               {submitting ? "Submitting…" : "Submit anonymous report"}
//             </button>

//             {reportMsg && (
//               <div style={{ padding:"12px 14px", borderRadius:8, background:"#F0FDF4", border:"1px solid #86EFAC", fontSize:13, color:"#166534" }}>
//                 ✓ {reportMsg}
//               </div>
//             )}
//           </form>
//         </div>
//       )}
//     </div>
//   );
// }




import { useEffect, useState, useRef } from "react";
import {
  MapContainer, TileLayer, GeoJSON,
  CircleMarker, Popup, useMap
} from "react-leaflet";
import "leaflet/dist/leaflet.css";

interface FeatProps {
  state: string; district: string; label: string;
  crime_score: number; ncrb_score: number; community_score: number;
  risk_level: "High" | "Medium" | "Low";
  category: string; year: number; is_district: boolean;
}
interface GeoData { type: string; features: Array<{ type: string; properties: FeatProps; geometry: object }>; }
interface Pin { type: string; state: string; district: string; city: string; lat: number; lng: number; timestamp: string; }
interface Category { key: string; label: string; }
interface ReportForm { incident_type: string; state: string; district: string; city: string; }

function scoreColor(s: number) {
  if (s >= 65) return "#DC2626";
  if (s >= 35) return "#F59E0B";
  if (s > 0) return "#16A34A";
  return "#D1D5DB";
}
function scoreOpacity(s: number) { return s > 0 ? 0.30 + (s / 100) * 0.55 : 0.15; }

function FitIndia() {
  const map = useMap();
  useEffect(() => { map.fitBounds([[6.5, 68.0], [37.5, 97.5]]); }, [map]);
  return null;
}

function ZoomTN({ trigger }: { trigger: number }) {
  const map = useMap();
  useEffect(() => {
    if (trigger > 0) map.flyTo([11.1271, 78.6569], 7, { duration: 1.2 });
  }, [trigger, map]);
  return null;
}

function ResetIndia({ trigger }: { trigger: number }) {
  const map = useMap();
  useEffect(() => {
    if (trigger > 0) map.flyTo([22.5, 82.5], 4, { duration: 1.2 });
  }, [trigger, map]);
  return null;
}

const API = "http://localhost:8000";

// Exact CAPS names from GeoJSON
const TN_DISTRICTS_CAPS = [
  "ARIYALUR", "CHENGALPATTU", "CHENNAI", "COIMBATORE", "CUDDALORE", "DHARMAPURI",
  "DINDIGUL", "ERODE", "KALLAKKURICHI", "KANCHIPURAM", "KANNIYAKUMARI", "KARUR",
  "KRISHNAGIRI", "MADURAI", "MAYILADUTHURAI", "NAGAPATTINAM", "NAMAKKAL", "PERAMBALUR",
  "PUDUKKOTTAI", "RAMANATHAPURAM", "RANIPET", "SALEM", "SIVAGANGA", "TENKASI",
  "THANJAVUR", "THE NILGIRIS", "THENI", "THIRUVALLUR", "THIRUVARUR", "THOOTHUKUDI",
  "TIRUCHIRAPPALLI", "TIRUNELVELI", "TIRUPATHUR", "TIRUPPUR", "TIRUVANNAMALAI",
  "VELLORE", "VILUPPURAM", "VIRUDHUNAGAR",
];

const ALL_STATES = [
  "Andhra Pradesh", "Arunachal Pradesh", "Assam", "Bihar", "Chhattisgarh", "Goa",
  "Gujarat", "Haryana", "Himachal Pradesh", "Jharkhand", "Karnataka", "Kerala",
  "Madhya Pradesh", "Maharashtra", "Manipur", "Meghalaya", "Mizoram", "Nagaland",
  "Odisha", "Punjab", "Rajasthan", "Sikkim", "Tamil Nadu", "Telangana", "Tripura",
  "Uttar Pradesh", "Uttarakhand", "West Bengal", "Delhi", "Chandigarh",
  "Jammu & Kashmir", "Ladakh", "Puducherry", "Andaman & Nicobar Islands",
  "Dadra & Nagar Haveli", "Daman & Diu", "Lakshadweep",
];

export default function SafeMapPanel() {
  const [geoData, setGeoData] = useState<GeoData | null>(null);
  const [pins, setPins] = useState<Pin[]>([]);
  const [categories, setCategories] = useState<Category[]>([]);
  const [activeCategory, setCategory] = useState("domestic_violence");
  const [activeYear, setYear] = useState(2023);
  const [loading, setLoading] = useState(false);
  const [showReport, setShowReport] = useState(false);
  const [zoomTN, setZoomTN] = useState(0);
  const [resetIndia, setResetIndia] = useState(0);
  const [hovered, setHovered] = useState<FeatProps | null>(null);
  const [form, setForm] = useState<ReportForm>({
    incident_type: "", state: "", district: "", city: ""
  });
  const [reportMsg, setReportMsg] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const geoRef = useRef<any>(null);

  // Load categories
  useEffect(() => {
    fetch(`${API}/api/safemap/categories`)
      .then(r => r.json())
      .then(d => { if (d.categories) setCategories(d.categories); })
      .catch(e => console.error("Categories fetch error:", e));
  }, []);

  // Load map data
  useEffect(() => {
    setLoading(true);
    Promise.all([
      fetch(`${API}/api/safemap/geojson?category=${activeCategory}&year=${activeYear}`).then(r => r.json()),
      fetch(`${API}/api/safemap/pins?category=${activeCategory}`).then(r => r.json()),
    ])
      .then(([geo, pd]) => { setGeoData(geo); setPins(pd.pins ?? []); })
      .catch(e => console.error("Map data error:", e))
      .finally(() => setLoading(false));
  }, [activeCategory, activeYear]);

  function refreshPins() {
    fetch(`${API}/api/safemap/pins?category=${activeCategory}`)
      .then(r => r.json()).then(d => setPins(d.pins ?? []));
  }

  function styleFeature(feature: any) {
    const s = feature?.properties?.crime_score ?? 0;
    const isTN = feature?.properties?.is_district === true;
    return {
      fillColor: scoreColor(s),
      fillOpacity: scoreOpacity(s),
      color: isTN ? "#1E3A6E" : "#ffffff",
      weight: isTN ? 1.0 : 0.5,
    };
  }

  function onEachFeature(feature: any, layer: any) {
    const p = feature.properties as FeatProps;
    layer.on({
      mouseover(e: any) {
        e.target.setStyle({ weight: 2.5, color: "#1E3A6E", fillOpacity: 0.92 });
        setHovered(p);
      },
      mouseout(e: any) {
        geoRef.current?.resetStyle(e.target);
        setHovered(null);
      },
    });
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!form.incident_type || !form.state || !form.city) return;
    setSubmitting(true); setReportMsg(null);
    try {
      const res = await fetch(`${API}/api/safemap/report`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(form),
      });
      const data = await res.json();
      setReportMsg(data.message);
      setForm({ incident_type: "", state: "", district: "", city: "" });
      setTimeout(refreshPins, 800);
    } catch {
      setReportMsg("Something went wrong. Please try again.");
    } finally {
      setSubmitting(false);
    }
  }

  const stats = geoData ? {
    high: geoData.features.filter(f => f.properties.risk_level === "High").length,
    medium: geoData.features.filter(f => f.properties.risk_level === "Medium").length,
    low: geoData.features.filter(f => f.properties.risk_level === "Low").length,
  } : null;

  const isTNState = form.state === "Tamil Nadu";

  return (
    <div style={{ height: "100%", display: "flex", flexDirection: "column", gap: 10 }}>

      {/* Header */}
      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", flexWrap: "wrap", gap: 8 }}>
        <div>
          <h2 style={{ fontSize: 15, fontWeight: 600, color: "#1E3A6E", margin: 0 }}>
            SafeMap — Crime Awareness
          </h2>
          <p style={{ fontSize: 11.5, color: "#6B7280", margin: 0 }}>
            India: state-level · Tamil Nadu: district-level · {activeYear}
          </p>
        </div>
        <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
          <button onClick={() => setResetIndia(r => r + 1)}
            style={{ padding: "5px 12px", fontSize: 11, borderRadius: 6, border: "1px solid #D1D5DB", background: "#fff", cursor: "pointer" }}>
            🌏 India view
          </button>
          <button onClick={() => setZoomTN(z => z + 1)}
            style={{ padding: "5px 12px", fontSize: 11, borderRadius: 6, border: "1px solid #1E3A6E", background: "#EEF2FF", color: "#1E3A6E", cursor: "pointer", fontWeight: 600 }}>
            🔍 Zoom Tamil Nadu
          </button>
          <button onClick={() => { setShowReport(!showReport); setReportMsg(null); }}
            style={{ padding: "5px 12px", fontSize: 11, fontWeight: 600, background: showReport ? "#6B7280" : "#DC2626", color: "#fff", border: "none", borderRadius: 6, cursor: "pointer" }}>
            {showReport ? "← Map" : "Report Incident"}
          </button>
        </div>
      </div>

      {!showReport ? (
        <>
          {/* Category filters */}
          <div style={{ display: "flex", gap: 6, flexWrap: "wrap", alignItems: "center" }}>
            <span style={{ fontSize: 11.5, color: "#6B7280", fontWeight: 500 }}>Category:</span>
            {categories.length === 0 && <span style={{ fontSize: 11, color: "#9CA3AF" }}>Loading…</span>}
            {categories.map(cat => (
              <button key={cat.key} onClick={() => setCategory(cat.key)} style={{
                padding: "3px 9px", fontSize: 10.5, borderRadius: 20,
                border: `1px solid ${activeCategory === cat.key ? "#1E3A6E" : "#D1D5DB"}`,
                background: activeCategory === cat.key ? "#1E3A6E" : "#fff",
                color: activeCategory === cat.key ? "#fff" : "#374151",
                cursor: "pointer", fontWeight: activeCategory === cat.key ? 600 : 400,
              }}>{cat.key.replace(/_/g, " ")}</button>
            ))}
            <div style={{ marginLeft: "auto", display: "flex", gap: 4, alignItems: "center" }}>
              <span style={{ fontSize: 11.5, color: "#6B7280" }}>Year:</span>
              <select value={activeYear} onChange={e => setYear(Number(e.target.value))}
                style={{ fontSize: 11.5, padding: "3px 6px", borderRadius: 6, border: "1px solid #D1D5DB" }}>
                {[2019, 2020, 2021, 2022, 2023].map(y => <option key={y} value={y}>{y}</option>)}
              </select>
            </div>
          </div>

          {/* Stats */}
          {stats && (
            <div style={{ display: "flex", gap: 8 }}>
              {[
                { label: "High Risk", count: stats.high, color: "#DC2626", bg: "#FEF2F2" },
                { label: "Medium Risk", count: stats.medium, color: "#D97706", bg: "#FEF3C7" },
                { label: "Low Risk", count: stats.low, color: "#16A34A", bg: "#F0FDF4" },
                { label: "Live Reports", count: pins.length, color: "#2563EB", bg: "#EFF6FF" },
              ].map(s => (
                <div key={s.label} style={{ flex: 1, padding: "7px 8px", borderRadius: 8, background: s.bg, textAlign: "center" }}>
                  <div style={{ fontSize: 18, fontWeight: 700, color: s.color }}>{s.count}</div>
                  <div style={{ fontSize: 9.5, color: "#6B7280", marginTop: 1 }}>{s.label}</div>
                </div>
              ))}
            </div>
          )}

          {/* TN note */}
          <div style={{ background: "#EEF2FF", borderRadius: 6, padding: "6px 10px", fontSize: 11, color: "#3730A3" }}>
            💡 <b>Tamil Nadu</b> shows all <b>38 districts</b> individually coloured by crime score.
            Click <b>Zoom Tamil Nadu</b> for a close-up view. Hover any region for details.
          </div>

          {/* Map */}
          <div style={{ flex: 1, minHeight: 360, borderRadius: 10, overflow: "hidden", border: "1px solid #E5E7EB", position: "relative" }}>
            {loading && (
              <div style={{ position: "absolute", inset: 0, zIndex: 1000, display: "flex", alignItems: "center", justifyContent: "center", background: "rgba(255,255,255,0.85)", fontSize: 13, color: "#6B7280" }}>
                Loading map data…
              </div>
            )}
            <MapContainer center={[22.5, 82.5]} zoom={4} style={{ height: "100%", width: "100%" }} scrollWheelZoom>
              <FitIndia />
              <ZoomTN trigger={zoomTN} />
              <ResetIndia trigger={resetIndia} />
              <TileLayer
                url="https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png"
                attribution='&copy; <a href="https://carto.com/">CARTO</a>'
              />
              {geoData && geoData.features.length > 0 && (
                <GeoJSON
                  key={`${activeCategory}-${activeYear}-${geoData.features.length}`}
                  ref={geoRef}
                  data={geoData as any}
                  style={styleFeature}
                  onEachFeature={onEachFeature}
                />
              )}
              {pins.map((pin, i) => (
                <CircleMarker key={`pin-${i}`} center={[pin.lat, pin.lng]} radius={8}
                  pathOptions={{ fillColor: "#2563EB", fillOpacity: 0.9, color: "#fff", weight: 2 }}>
                  <Popup>
                    <div style={{ fontSize: 12, minWidth: 160 }}>
                      <div style={{ fontWeight: 600, color: "#1E3A6E", marginBottom: 4 }}>📍 Community Report</div>
                      <div><b>Type:</b> {pin.type}</div>
                      {pin.district && <div><b>District:</b> {pin.district}</div>}
                      <div><b>City:</b> {pin.city}</div>
                      <div><b>State:</b> {pin.state}</div>
                      <div style={{ color: "#9CA3AF", fontSize: 10.5, marginTop: 4 }}>
                        {new Date(pin.timestamp).toLocaleString("en-IN")}
                      </div>
                    </div>
                  </Popup>
                </CircleMarker>
              ))}
            </MapContainer>
          </div>

          {/* Hover tooltip */}
          {hovered && (
            <div style={{ padding: "9px 14px", background: "#F8FAFC", borderRadius: 8, border: "1px solid #E5E7EB", display: "flex", gap: 18, flexWrap: "wrap", fontSize: 12 }}>
              <div>
                <b style={{ color: "#1E3A6E" }}>
                  {hovered.is_district ? `${hovered.label}, Tamil Nadu` : hovered.state}
                </b>
                {hovered.is_district && (
                  <span style={{ marginLeft: 6, fontSize: 10, color: "#6B7280", background: "#EEF2FF", padding: "1px 6px", borderRadius: 10 }}>district</span>
                )}
              </div>
              <div>Risk: <b style={{ color: hovered.risk_level === "High" ? "#DC2626" : hovered.risk_level === "Medium" ? "#D97706" : "#16A34A" }}>{hovered.risk_level}</b></div>
              <div>Score: <b>{hovered.crime_score}/100</b></div>
              <div>NCRB rate: <b>{hovered.ncrb_score}</b></div>
              {hovered.community_score > 0 && <div>Community: <b>+{hovered.community_score}</b></div>}
            </div>
          )}

          {/* Legend */}
          <div style={{ display: "flex", gap: 14, alignItems: "center", fontSize: 11, color: "#6B7280", flexWrap: "wrap" }}>
            <span style={{ fontWeight: 600 }}>Legend:</span>
            {[
              ["#DC2626", "High (≥65)"],
              ["#F59E0B", "Medium (35–65)"],
              ["#16A34A", "Low (<35)"],
              ["#D1D5DB", "No data"],
              ["#2563EB", "Community report"],
            ].map(([c, l]) => (
              <div key={l} style={{ display: "flex", alignItems: "center", gap: 4 }}>
                <div style={{ width: 11, height: 11, borderRadius: "50%", background: c }} />{l}
              </div>
            ))}
          </div>
        </>
      ) : (
        /* Report Form */
        <div style={{ maxWidth: 500 }}>
          <div style={{ background: "#F0FDF4", border: "1px solid #86EFAC", borderRadius: 8, padding: "12px 14px", marginBottom: 14, fontSize: 12.5, color: "#166534", display: "flex", gap: 8 }}>
            <span>🔒</span>
            <span>Completely anonymous. No personal info, IP address, or account stored. Your pin appears on the map immediately after submission.</span>
          </div>

          <form onSubmit={handleSubmit} style={{ display: "flex", flexDirection: "column", gap: 12 }}>
            <div style={{ display: "flex", flexDirection: "column", gap: 5 }}>
              <label style={{ fontSize: 13, fontWeight: 500, color: "#374151" }}>Type of incident</label>
              <select value={form.incident_type} onChange={e => setForm({ ...form, incident_type: e.target.value })}
                style={{ padding: "8px 10px", borderRadius: 8, border: "1px solid #D1D5DB", fontSize: 13 }} required>
                <option value="">Select type…</option>
                {categories.map(c => <option key={c.key} value={c.label}>{c.label}</option>)}
              </select>
            </div>

            <div style={{ display: "flex", flexDirection: "column", gap: 5 }}>
              <label style={{ fontSize: 13, fontWeight: 500, color: "#374151" }}>State</label>
              <select value={form.state} onChange={e => setForm({ ...form, state: e.target.value, district: "" })}
                style={{ padding: "8px 10px", borderRadius: 8, border: "1px solid #D1D5DB", fontSize: 13 }} required>
                <option value="">Select state…</option>
                {ALL_STATES.map(s => <option key={s} value={s}>{s}</option>)}
              </select>
            </div>

            {isTNState && (
              <div style={{ display: "flex", flexDirection: "column", gap: 5 }}>
                <label style={{ fontSize: 13, fontWeight: 500, color: "#374151" }}>
                  District
                  <span style={{ fontSize: 11, fontWeight: 400, color: "#2563EB", marginLeft: 6 }}>
                    (pin will appear inside this district on the map)
                  </span>
                </label>
                <select value={form.district} onChange={e => setForm({ ...form, district: e.target.value })}
                  style={{ padding: "8px 10px", borderRadius: 8, border: "1px solid #1E3A6E", fontSize: 13 }} required={isTNState}>
                  <option value="">Select district…</option>
                  {TN_DISTRICTS_CAPS.map(d => (
                    <option key={d} value={d}>
                      {d.split(" ").map(w => w.charAt(0) + w.slice(1).toLowerCase()).join(" ")}
                    </option>
                  ))}
                </select>
              </div>
            )}

            <div style={{ display: "flex", flexDirection: "column", gap: 5 }}>
              <label style={{ fontSize: 13, fontWeight: 500, color: "#374151" }}>City / Area / Locality</label>
              <input type="text" value={form.city} onChange={e => setForm({ ...form, city: e.target.value })}
                placeholder={isTNState ? "e.g. Anna Nagar, T. Nagar, Adyar, Velachery…" : "e.g. city name"}
                style={{ padding: "8px 10px", borderRadius: 8, border: "1px solid #D1D5DB", fontSize: 13 }} required />
            </div>

            <button type="submit" disabled={submitting} style={{
              padding: 10, background: "#1E3A6E", color: "#fff", border: "none",
              borderRadius: 8, fontSize: 14, fontWeight: 600,
              cursor: submitting ? "not-allowed" : "pointer", opacity: submitting ? 0.7 : 1,
            }}>
              {submitting ? "Submitting…" : "Submit anonymous report"}
            </button>

            {reportMsg && (
              <div style={{ padding: "12px 14px", borderRadius: 8, background: "#F0FDF4", border: "1px solid #86EFAC", fontSize: 13, color: "#166534" }}>
                ✓ {reportMsg}
              </div>
            )}
          </form>
        </div>
      )}
    </div>
  );
}