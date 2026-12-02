// // // /**
// // //  * api.ts
// // //  * ------
// // //  * Thin typed client for the Digital Lawyer FastAPI backend.
// // //  * Base URL assumes the backend is running locally on port 8000
// // //  * (see backend/.env -> HOST / PORT).
// // //  */

// // // const API_BASE = "http://127.0.0.1:8000";

// // // export interface ChatResponse {
// // //   answer: string;
// // //   sources: string[];
// // //   confidence: "High" | "Medium" | "Low";
// // // }

// // // export interface ClauseAnalysis {
// // //   clause_number: number;
// // //   clause_text: string;
// // //   summary: string;
// // //   risk_level: "High" | "Medium" | "Low" | "None";
// // //   risk_reason: string;
// // //   responsibilities: string;
// // //   penalty: string;
// // // }

// // // export interface AnalysisResponse {
// // //   document_type_guess: string;
// // //   overall_summary: string;
// // //   risk_score: number;
// // //   risk_level: "High" | "Medium" | "Low";
// // //   missing_clauses: string[];
// // //   clauses: ClauseAnalysis[];
// // // }

// // // export interface LawRecommendationResponse {
// // //   situation: string;
// // //   applicable_laws: string[];
// // //   civil_remedies: string[];
// // //   consumer_remedies: string[];
// // //   recommended_next_steps: string[];
// // //   relevant_portals: { name: string; url_or_description: string }[];
// // //   sources: string[];
// // // }

// // // async function handleResponse<T>(res: Response): Promise<T> {
// // //   if (!res.ok) {
// // //     let detail = `Request failed with status ${res.status}`;
// // //     try {
// // //       const body = await res.json();
// // //       detail = body.detail ?? detail;
// // //     } catch {
// // //       /* ignore parse failure, use default detail */
// // //     }
// // //     throw new Error(detail);
// // //   }
// // //   return res.json() as Promise<T>;
// // // }

// // // export const api = {
// // //   async chat(question: string, sessionId = "default"): Promise<ChatResponse> {
// // //     const res = await fetch(`${API_BASE}/api/chat`, {
// // //       method: "POST",
// // //       headers: { "Content-Type": "application/json" },
// // //       body: JSON.stringify({ question, session_id: sessionId }),
// // //     });
// // //     return handleResponse<ChatResponse>(res);
// // //   },

// // //   async analyzeDocument(file: File, sessionId = "default"): Promise<AnalysisResponse> {
// // //     const formData = new FormData();
// // //     formData.append("file", file);
// // //     const res = await fetch(
// // //       `${API_BASE}/api/analyze-document?session_id=${encodeURIComponent(sessionId)}`,
// // //       { method: "POST", body: formData }
// // //     );
// // //     return handleResponse<AnalysisResponse>(res);
// // //   },

// // //   async recommendLaw(situation: string, sessionId = "default"): Promise<LawRecommendationResponse> {
// // //     const res = await fetch(`${API_BASE}/api/recommend-law`, {
// // //       method: "POST",
// // //       headers: { "Content-Type": "application/json" },
// // //       body: JSON.stringify({ situation, session_id: sessionId }),
// // //     });
// // //     return handleResponse<LawRecommendationResponse>(res);
// // //   },

// // //   async generateReport(sessionId = "default", documentName = "Uploaded Document"): Promise<Blob> {
// // //     const res = await fetch(`${API_BASE}/api/generate-report`, {
// // //       method: "POST",
// // //       headers: { "Content-Type": "application/json" },
// // //       body: JSON.stringify({ session_id: sessionId, document_name: documentName }),
// // //     });
// // //     if (!res.ok) {
// // //       const body = await res.json().catch(() => ({ detail: "Report generation failed" }));
// // //       throw new Error(body.detail ?? "Report generation failed");
// // //     }
// // //     return res.blob();
// // //   },

// // //   async health() {
// // //     const res = await fetch(`${API_BASE}/api/health`);
// // //     return handleResponse<{ status: string; vector_store_loaded: boolean; chunks_indexed: number; gemini_model: string }>(res);
// // //   },
// // // };




// // /**
// //  * api.ts
// //  * ------
// //  * Thin typed client for the Digital Lawyer FastAPI backend.
// //  * Base URL assumes the backend is running locally on port 8000
// //  * (see backend/.env -> HOST / PORT).
// //  */

// // const API_BASE = "http://127.0.0.1:8000";

// // export interface ComplaintDraft {
// //   incident_type: string;
// //   location: string;
// //   subject: string;
// //   authority_name: string;
// //   authority_contact: string;
// //   body: string;
// //   enclosures: string[];
// //   applicable_provisions: string[];
// //   generated_at: string;
// // }

// // export interface ChatResponse {
// //   answer: string;
// //   sources: string[];
// //   confidence: "High" | "Medium" | "Low";
// //   used_fallback: boolean;
// //   complaint_intent: boolean;
// //   complaint_ready: boolean;
// //   complaint_draft: ComplaintDraft | null;
// //   complaint_pdf_url?: string;
// // }

// // export interface ClauseAnalysis {
// //   clause_number: number;
// //   clause_text: string;
// //   summary: string;
// //   risk_level: "High" | "Medium" | "Low" | "None";
// //   risk_reason: string;
// //   responsibilities: string;
// //   penalty: string;
// // }

// // export interface AnalysisResponse {
// //   document_type_guess: string;
// //   overall_summary: string;
// //   risk_score: number;
// //   risk_level: "High" | "Medium" | "Low";
// //   missing_clauses: string[];
// //   clauses: ClauseAnalysis[];
// // }

// // export interface LawRecommendationResponse {
// //   situation: string;
// //   applicable_laws: string[];
// //   civil_remedies: string[];
// //   consumer_remedies: string[];
// //   recommended_next_steps: string[];
// //   relevant_portals: { name: string; url_or_description: string }[];
// //   sources: string[];
// // }

// // async function handleResponse<T>(res: Response): Promise<T> {
// //   if (!res.ok) {
// //     let detail = `Request failed with status ${res.status}`;
// //     try {
// //       const body = await res.json();
// //       detail = body.detail ?? detail;
// //     } catch {
// //       /* ignore parse failure, use default detail */
// //     }
// //     throw new Error(detail);
// //   }
// //   return res.json() as Promise<T>;
// // }

// // export const api = {
// //   async chat(question: string, sessionId = "default"): Promise<ChatResponse> {
// //     const res = await fetch(`${API_BASE}/api/chat`, {
// //       method: "POST",
// //       headers: { "Content-Type": "application/json" },
// //       body: JSON.stringify({ question, session_id: sessionId }),
// //     });
// //     return handleResponse<ChatResponse>(res);
// //   },

// //   async analyzeDocument(file: File, sessionId = "default"): Promise<AnalysisResponse> {
// //     const formData = new FormData();
// //     formData.append("file", file);
// //     const res = await fetch(
// //       `${API_BASE}/api/analyze-document?session_id=${encodeURIComponent(sessionId)}`,
// //       { method: "POST", body: formData }
// //     );
// //     return handleResponse<AnalysisResponse>(res);
// //   },

// //   async recommendLaw(situation: string, sessionId = "default"): Promise<LawRecommendationResponse> {
// //     const res = await fetch(`${API_BASE}/api/recommend-law`, {
// //       method: "POST",
// //       headers: { "Content-Type": "application/json" },
// //       body: JSON.stringify({ situation, session_id: sessionId }),
// //     });
// //     return handleResponse<LawRecommendationResponse>(res);
// //   },

// //   async generateReport(sessionId = "default", documentName = "Uploaded Document"): Promise<Blob> {
// //     const res = await fetch(`${API_BASE}/api/generate-report`, {
// //       method: "POST",
// //       headers: { "Content-Type": "application/json" },
// //       body: JSON.stringify({ session_id: sessionId, document_name: documentName }),
// //     });
// //     if (!res.ok) {
// //       const body = await res.json().catch(() => ({ detail: "Report generation failed" }));
// //       throw new Error(body.detail ?? "Report generation failed");
// //     }
// //     return res.blob();
// //   },

// //   async health() {
// //     const res = await fetch(`${API_BASE}/api/health`);
// //     return handleResponse<{ status: string; vector_store_loaded: boolean; chunks_indexed: number; gemini_model: string }>(res);
// //   },
// // };




// /**
//  * api.ts
//  * ------
//  * Thin typed client for the Digital Lawyer FastAPI backend.
//  * Base URL assumes the backend is running locally on port 8000
//  * (see backend/.env -> HOST / PORT).
//  */

// const API_BASE = "http://127.0.0.1:8000";

// export interface ComplaintDraft {
//   incident_type: string;
//   location: string;
//   subject: string;
//   authority_name: string;
//   authority_contact: string;
//   body: string;
//   enclosures: string[];
//   applicable_provisions: string[];
//   generated_at: string;
// }

// export interface ChatResponse {
//   answer: string;
//   sources: string[];
//   confidence: "High" | "Medium" | "Low";
//   used_fallback: boolean;
//   complaint_intent: boolean;
//   complaint_ready: boolean;
//   complaint_draft: ComplaintDraft | null;
//   complaint_pdf_url?: string;
// }

// export interface ClauseAnalysis {
//   clause_number: number;
//   clause_text: string;
//   summary: string;
//   risk_level: "High" | "Medium" | "Low" | "None";
//   risk_reason: string;
//   responsibilities: string;
//   penalty: string;
// }

// export interface AnalysisResponse {
//   document_type_guess: string;
//   overall_summary: string;
//   risk_score: number;
//   risk_level: "High" | "Medium" | "Low";
//   missing_clauses: string[];
//   clauses: ClauseAnalysis[];
// }

// export interface LawRecommendationResponse {
//   situation: string;
//   applicable_laws: string[];
//   civil_remedies: string[];
//   consumer_remedies: string[];
//   recommended_next_steps: string[];
//   relevant_portals: { name: string; url_or_description: string }[];
//   sources: string[];
// }

// async function handleResponse<T>(res: Response): Promise<T> {
//   if (!res.ok) {
//     let detail = `Request failed with status ${res.status}`;
//     try {
//       const body = await res.json();
//       detail = body.detail ?? detail;
//     } catch {
//       /* ignore parse failure, use default detail */
//     }
//     throw new Error(detail);
//   }
//   return res.json() as Promise<T>;
// }

// export const api = {
//   async chat(question: string, sessionId = "default", language = "en"): Promise<ChatResponse> {
//     const res = await fetch(`${API_BASE}/api/chat`, {
//       method: "POST",
//       headers: { "Content-Type": "application/json" },
//       body: JSON.stringify({ question, session_id: sessionId, language }),
//     });
//     return handleResponse<ChatResponse>(res);
//   },

//   async textToSpeech(text: string, language = "en"): Promise<Blob> {
//     const res = await fetch(`${API_BASE}/api/tts`, {
//       method: "POST",
//       headers: { "Content-Type": "application/json" },
//       body: JSON.stringify({ text, language }),
//     });
//     if (!res.ok) {
//       const body = await res.json().catch(() => ({ detail: "Text-to-speech failed" }));
//       throw new Error(body.detail ?? "Text-to-speech failed");
//     }
//     return res.blob();
//   },

//   async analyzeDocument(file: File, sessionId = "default"): Promise<AnalysisResponse> {
//     const formData = new FormData();
//     formData.append("file", file);
//     const res = await fetch(
//       `${API_BASE}/api/analyze-document?session_id=${encodeURIComponent(sessionId)}`,
//       { method: "POST", body: formData }
//     );
//     return handleResponse<AnalysisResponse>(res);
//   },

//   async recommendLaw(situation: string, sessionId = "default"): Promise<LawRecommendationResponse> {
//     const res = await fetch(`${API_BASE}/api/recommend-law`, {
//       method: "POST",
//       headers: { "Content-Type": "application/json" },
//       body: JSON.stringify({ situation, session_id: sessionId }),
//     });
//     return handleResponse<LawRecommendationResponse>(res);
//   },

//   async generateReport(sessionId = "default", documentName = "Uploaded Document"): Promise<Blob> {
//     const res = await fetch(`${API_BASE}/api/generate-report`, {
//       method: "POST",
//       headers: { "Content-Type": "application/json" },
//       body: JSON.stringify({ session_id: sessionId, document_name: documentName }),
//     });
//     if (!res.ok) {
//       const body = await res.json().catch(() => ({ detail: "Report generation failed" }));
//       throw new Error(body.detail ?? "Report generation failed");
//     }
//     return res.blob();
//   },

//   async health() {
//     const res = await fetch(`${API_BASE}/api/health`);
//     return handleResponse<{ status: string; vector_store_loaded: boolean; chunks_indexed: number; gemini_model: string }>(res);
//   },
// };



/**
 * api.ts
 * ------
 * Thin typed client for the Digital Lawyer FastAPI backend.
 * Base URL assumes the backend is running locally on port 8000
 * (see backend/.env -> HOST / PORT).
 */

const API_BASE = "http://127.0.0.1:8000";

export interface ComplaintDraft {
  incident_type: string;
  location: string;
  subject: string;
  authority_name: string;
  authority_contact: string;
  body: string;
  enclosures: string[];
  applicable_provisions: string[];
  generated_at: string;
}

export interface OfficialResource {
  name: string;
  description: string;
  url: string;
}

export interface ChatResponse {
  answer: string;
  sources: string[];
  confidence: "High" | "Medium" | "Low";
  used_fallback: boolean;
  complaint_intent: boolean;
  complaint_ready: boolean;
  complaint_draft: ComplaintDraft | null;
  complaint_pdf_url?: string;
  official_resources?: OfficialResource[];
}

export interface ClauseAnalysis {
  clause_number: number;
  clause_text: string;
  summary: string;
  risk_level: "High" | "Medium" | "Low" | "None";
  risk_reason: string;
  responsibilities: string;
  penalty: string;
}

export interface AnalysisResponse {
  document_type_guess: string;
  overall_summary: string;
  risk_score: number;
  risk_level: "High" | "Medium" | "Low";
  missing_clauses: string[];
  clauses: ClauseAnalysis[];
}

export interface LawIssue {
  category: string;
  identified_problem: string;
  explanation: string;
}

export interface ApplicableLawStructured {
  law_name: string;
  section: string;
  why_relevant: string;
}

export interface RemedyOption {
  route: string;
  suitability: string;
  action: string;
}

export interface LegalEligibility {
  why_it_applies: string;
  conditions_to_verify: string[];
}

export interface RequiredDocument {
  name: string;
  type: string;
}

export interface OfficialPortal {
  name: string;
  authority: string;
  description: string;
  url: string;
}

export interface LawRecommendationResponse {
  situation: string;
  legal_issue?: LawIssue;
  applicable_laws_structured?: ApplicableLawStructured[];
  remedies?: RemedyOption[];
  eligibility?: LegalEligibility;
  required_documents?: RequiredDocument[];
  action_plan?: string[];
  official_portals?: OfficialPortal[];
  // Legacy compatibility fields
  applicable_laws: string[];
  civil_remedies: string[];
  consumer_remedies: string[];
  recommended_next_steps: string[];
  relevant_portals: { name: string; url_or_description: string }[];
  sources: string[];
}

async function handleResponse<T>(res: Response): Promise<T> {
  if (!res.ok) {
    let detail = `Request failed with status ${res.status}`;
    try {
      const body = await res.json();
      detail = body.detail ?? detail;
    } catch {
      /* ignore parse failure, use default detail */
    }
    throw new Error(detail);
  }
  return res.json() as Promise<T>;
}

export const api = {
  async chat(question: string, sessionId = "default", language = "en"): Promise<ChatResponse> {
    const res = await fetch(`${API_BASE}/api/chat`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question, session_id: sessionId, language }),
    });
    return handleResponse<ChatResponse>(res);
  },

  async textToSpeech(text: string, language = "en"): Promise<Blob> {
    const res = await fetch(`${API_BASE}/api/tts`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text, language }),
    });
    if (!res.ok) {
      const body = await res.json().catch(() => ({ detail: "Text-to-speech failed" }));
      throw new Error(body.detail ?? "Text-to-speech failed");
    }
    return res.blob();
  },

  async analyzeDocument(file: File, sessionId = "default"): Promise<AnalysisResponse> {
    const formData = new FormData();
    formData.append("file", file);
    const res = await fetch(
      `${API_BASE}/api/analyze-document?session_id=${encodeURIComponent(sessionId)}`,
      { method: "POST", body: formData }
    );
    return handleResponse<AnalysisResponse>(res);
  },

  async recommendLaw(situation: string, sessionId = "default"): Promise<LawRecommendationResponse> {
    const res = await fetch(`${API_BASE}/api/recommend-law`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ situation, session_id: sessionId }),
    });
    return handleResponse<LawRecommendationResponse>(res);
  },

  async generateReport(sessionId = "default", documentName = "Uploaded Document"): Promise<Blob> {
    const res = await fetch(`${API_BASE}/api/generate-report`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ session_id: sessionId, document_name: documentName }),
    });
    if (!res.ok) {
      const body = await res.json().catch(() => ({ detail: "Report generation failed" }));
      throw new Error(body.detail ?? "Report generation failed");
    }
    return res.blob();
  },

  async health() {
    const res = await fetch(`${API_BASE}/api/health`);
    return handleResponse<{ status: string; vector_store_loaded: boolean; chunks_indexed: number; gemini_model: string }>(res);
  },
};