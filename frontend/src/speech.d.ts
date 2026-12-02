// Minimal ambient declarations for the Web Speech API.
// TypeScript's default lib doesn't ship these, and browser support is
// vendor-prefixed (webkitSpeechRecognition), so ChatPanel.tsx accesses
// them via `window as any` and this file just silences the editor/IDE.
// Add this file anywhere under src/ (e.g. src/speech.d.ts) - no import
// needed, TS picks up .d.ts files automatically.

interface Window {
  SpeechRecognition?: any;
  webkitSpeechRecognition?: any;
}