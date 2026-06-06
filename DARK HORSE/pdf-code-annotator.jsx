import { useState, useRef, useCallback, useEffect } from "react";

const FONTS = {
  mono: "'Fira Code', 'Cascadia Code', 'Courier New', monospace",
  ui: "'DM Sans', 'Segoe UI', sans-serif",
};

const LANGUAGES = ["javascript", "python", "java", "c++", "typescript", "sql", "bash", "json", "html", "css", "rust", "go"];

const COLORS = {
  bg: "#0d0f14",
  surface: "#13161e",
  panel: "#1a1d28",
  border: "#252836",
  accent: "#5c6ef8",
  accentGlow: "#5c6ef820",
  green: "#3ddc97",
  amber: "#f5a623",
  red: "#ff4d6d",
  text: "#e8eaf0",
  muted: "#6b7280",
  code: "#a9b1d6",
};

// Simple syntax highlighter (CSS class coloring via spans)
function highlight(code, lang) {
  if (!code) return "";
  const escape = (s) => s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  let h = escape(code);

  const keywords = {
    javascript: /\b(const|let|var|function|return|if|else|for|while|class|import|export|from|async|await|new|this|typeof|=>)\b/g,
    python: /\b(def|class|return|import|from|if|else|elif|for|while|with|as|try|except|finally|lambda|True|False|None|and|or|not|in|is)\b/g,
    typescript: /\b(const|let|var|function|return|if|else|for|while|class|import|export|from|async|await|new|this|typeof|interface|type|enum|=>)\b/g,
    sql: /\b(SELECT|FROM|WHERE|JOIN|ON|AS|INSERT|UPDATE|DELETE|CREATE|TABLE|INDEX|ORDER|BY|GROUP|HAVING|LIMIT|OFFSET|AND|OR|NOT|IN|IS|NULL|INNER|LEFT|RIGHT|OUTER)\b/gi,
    bash: /\b(echo|cd|ls|mkdir|rm|cp|mv|grep|sed|awk|cat|find|chmod|sudo|apt|npm|pip|git)\b/g,
  };

  const kw = keywords[lang] || keywords.javascript;
  h = h.replace(kw, `<span style="color:#c792ea;font-weight:600">$1</span>`);
  // Strings
  h = h.replace(/(["'`])(.*?)\1/g, `<span style="color:#c3e88d">$1$2$1</span>`);
  // Numbers
  h = h.replace(/\b(\d+\.?\d*)\b/g, `<span style="color:#f78c6c">$1</span>`);
  // Comments
  h = h.replace(/(\/\/[^\n]*|#[^\n]*)/g, `<span style="color:#546e7a;font-style:italic">$1</span>`);
  return h;
}

// PDF.js loaded from CDN
function usePdfJs() {
  const [ready, setReady] = useState(false);
  useEffect(() => {
    if (window.pdfjsLib) { setReady(true); return; }
    const script = document.createElement("script");
    script.src = "https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/pdf.min.js";
    script.onload = () => {
      window.pdfjsLib.GlobalWorkerOptions.workerSrc =
        "https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/pdf.worker.min.js";
      setReady(true);
    };
    document.head.appendChild(script);
  }, []);
  return ready;
}

export default function App() {
  const pdfReady = usePdfJs();
  const [pdfDoc, setPdfDoc] = useState(null);
  const [pdfFile, setPdfFile] = useState(null);
  const [pageCount, setPageCount] = useState(0);
  const [currentPage, setCurrentPage] = useState(1);
  const [scale, setScale] = useState(1.3);
  const [annotations, setAnnotations] = useState([]); // {id, page, x, y, w, h, code, lang, label}
  const [selected, setSelected] = useState(null);
  const [placing, setPlacing] = useState(false);
  const [dragging, setDragging] = useState(null);
  const [editMode, setEditMode] = useState(false);
  const [tab, setTab] = useState("code"); // code | settings
  const canvasRef = useRef(null);
  const overlayRef = useRef(null);
  const fileInputRef = useRef(null);
  const renderTaskRef = useRef(null);
  const [renderVersion, setRenderVersion] = useState(0);
  const [status, setStatus] = useState("Upload a PDF to get started");
  const [pageRendered, setPageRendered] = useState(false);

  const newAnnotation = () => ({
    id: Date.now(),
    page: currentPage,
    x: 60, y: 80, w: 420, h: 200,
    code: "// Your code here\nfunction example() {\n  return 'Hello, PDF!';\n}",
    lang: "javascript",
    label: "Snippet",
    theme: "dark",
    fontSize: 12,
  });

  const [draft, setDraft] = useState(newAnnotation());

  // Load PDF
  const loadPdf = useCallback(async (file) => {
    if (!pdfReady || !file) return;
    setStatus("Loading PDF…");
    const ab = await file.arrayBuffer();
    const doc = await window.pdfjsLib.getDocument({ data: ab }).promise;
    setPdfDoc(doc);
    setPdfFile(file);
    setPageCount(doc.numPages);
    setCurrentPage(1);
    setAnnotations([]);
    setSelected(null);
    setRenderVersion(v => v + 1);
    setStatus(`PDF loaded — ${doc.numPages} page${doc.numPages > 1 ? "s" : ""}`);
  }, [pdfReady]);

  // Render page
  useEffect(() => {
    if (!pdfDoc || !canvasRef.current) return;
    let cancelled = false;
    (async () => {
      try {
        if (renderTaskRef.current) { renderTaskRef.current.cancel(); }
        const page = await pdfDoc.getPage(currentPage);
        const vp = page.getViewport({ scale });
        const canvas = canvasRef.current;
        canvas.width = vp.width;
        canvas.height = vp.height;
        const ctx = canvas.getContext("2d");
        const task = page.render({ canvasContext: ctx, viewport: vp });
        renderTaskRef.current = task;
        await task.promise;
        if (!cancelled) setPageRendered(true);
      } catch (e) {
        if (e?.name !== "RenderingCancelledException") console.error(e);
      }
    })();
    return () => { cancelled = true; };
  }, [pdfDoc, currentPage, scale, renderVersion]);

  const pageAnnotations = annotations.filter(a => a.page === currentPage);

  const addAnnotation = () => {
    const a = { ...draft, id: Date.now(), page: currentPage };
    setAnnotations(prev => [...prev, a]);
    setSelected(a.id);
    setDraft(newAnnotation());
    setStatus("Annotation added ✓");
  };

  const removeAnnotation = (id) => {
    setAnnotations(prev => prev.filter(a => a.id !== id));
    if (selected === id) setSelected(null);
  };

  const updateAnnotation = (id, patch) => {
    setAnnotations(prev => prev.map(a => a.id === id ? { ...a, ...patch } : a));
  };

  const selectedAnn = annotations.find(a => a.id === selected);

  // Drag logic
  const startDrag = (e, id) => {
    e.stopPropagation();
    const ann = annotations.find(a => a.id === id);
    if (!ann) return;
    const startX = e.clientX - ann.x;
    const startY = e.clientY - ann.y;
    const onMove = (me) => {
      updateAnnotation(id, { x: me.clientX - startX, y: me.clientY - startY });
    };
    const onUp = () => {
      window.removeEventListener("mousemove", onMove);
      window.removeEventListener("mouseup", onUp);
    };
    window.addEventListener("mousemove", onMove);
    window.addEventListener("mouseup", onUp);
    setSelected(id);
  };

  // Export as annotated PDF (using pdf-lib via CDN)
  const exportPdf = async () => {
    if (!pdfFile || !window.PDFLib) {
      // Load pdf-lib if not loaded
      if (!window.PDFLib) {
        setStatus("Loading export library…");
        await new Promise((res) => {
          const s = document.createElement("script");
          s.src = "https://cdnjs.cloudflare.com/ajax/libs/pdf-lib/1.17.1/pdf-lib.min.js";
          s.onload = res;
          document.head.appendChild(s);
        });
      }
    }
    setStatus("Exporting annotated PDF…");
    try {
      const { PDFDocument, rgb, StandardFonts } = window.PDFLib;
      const ab = await pdfFile.arrayBuffer();
      const pdfLibDoc = await PDFDocument.load(ab);
      const font = await pdfLibDoc.embedFont(StandardFonts.Courier);
      const boldFont = await pdfLibDoc.embedFont(StandardFonts.CourierBold);

      for (const ann of annotations) {
        const pages = pdfLibDoc.getPages();
        const page = pages[ann.page - 1];
        if (!page) continue;
        const { width, height } = page.getSize();
        const scaleX = width / (canvasRef.current?.width || width);
        const scaleY = height / (canvasRef.current?.height || height);

        const rx = ann.x * scaleX;
        const ry = height - (ann.y * scaleY) - (ann.h * scaleY);
        const rw = ann.w * scaleX;
        const rh = ann.h * scaleY;
        const fs = (ann.fontSize || 12) * Math.min(scaleX, scaleY);

        // Background box
        page.drawRectangle({
          x: rx, y: ry, width: rw, height: rh,
          color: rgb(0.07, 0.08, 0.12),
          opacity: 0.93,
          borderColor: rgb(0.36, 0.43, 0.97),
          borderWidth: 1.5,
        });

        // Header bar
        const headerH = fs * 1.8;
        page.drawRectangle({
          x: rx, y: ry + rh - headerH, width: rw, height: headerH,
          color: rgb(0.1, 0.12, 0.2),
          opacity: 1,
        });

        // Label
        page.drawText(`${ann.label}  [${ann.lang}]`, {
          x: rx + 8 * scaleX, y: ry + rh - headerH + 4 * scaleY,
          size: fs * 0.85, font: boldFont,
          color: rgb(0.36, 0.43, 0.97),
        });

        // Code lines
        const lines = ann.code.split("\n");
        const lineH = fs * 1.45;
        const codeStartY = ry + rh - headerH - lineH;
        lines.forEach((line, i) => {
          const ly = codeStartY - i * lineH;
          if (ly < ry + 4) return;
          try {
            page.drawText(line.substring(0, 80), {
              x: rx + 10 * scaleX, y: ly,
              size: fs, font,
              color: rgb(0.66, 0.70, 0.85),
            });
          } catch {}
        });
      }

      const bytes = await pdfLibDoc.save();
      const blob = new Blob([bytes], { type: "application/pdf" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url; a.download = "annotated.pdf"; a.click();
      URL.revokeObjectURL(url);
      setStatus("Export complete ✓");
    } catch (err) {
      console.error(err);
      setStatus("Export failed — see console");
    }
  };

  const canvasW = canvasRef.current?.width || 800;
  const canvasH = canvasRef.current?.height || 600;

  return (
    <div style={{
      fontFamily: FONTS.ui, background: COLORS.bg, color: COLORS.text,
      minHeight: "100vh", display: "flex", flexDirection: "column",
    }}>
      {/* Top Bar */}
      <div style={{
        background: COLORS.surface, borderBottom: `1px solid ${COLORS.border}`,
        padding: "0 20px", height: 52, display: "flex", alignItems: "center",
        gap: 16, flexShrink: 0,
      }}>
        <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
          <div style={{
            width: 28, height: 28, borderRadius: 8, background: COLORS.accent,
            display: "flex", alignItems: "center", justifyContent: "center",
            fontSize: 14, fontWeight: 900, color: "#fff", letterSpacing: -1,
          }}>{"</>"}</div>
          <span style={{ fontWeight: 700, fontSize: 15, letterSpacing: -0.3 }}>PDF Code Annotator</span>
        </div>

        <div style={{ flex: 1 }} />

        {/* Status */}
        <span style={{ fontSize: 12, color: COLORS.muted }}>{status}</span>

        {/* Upload */}
        <button onClick={() => fileInputRef.current?.click()} style={btnStyle(COLORS.panel, COLORS.border)}>
          📄 Upload PDF
        </button>
        <input ref={fileInputRef} type="file" accept=".pdf" style={{ display: "none" }}
          onChange={e => e.target.files?.[0] && loadPdf(e.target.files[0])} />

        {/* Export */}
        {pdfDoc && (
          <button onClick={exportPdf} style={btnStyle(COLORS.accent, COLORS.accent, "#fff")}>
            ⬇ Export PDF
          </button>
        )}
      </div>

      <div style={{ flex: 1, display: "flex", overflow: "hidden" }}>
        {/* Left Panel */}
        <div style={{
          width: 300, background: COLORS.surface, borderRight: `1px solid ${COLORS.border}`,
          display: "flex", flexDirection: "column", flexShrink: 0, overflow: "hidden",
        }}>
          {/* Tabs */}
          <div style={{ display: "flex", borderBottom: `1px solid ${COLORS.border}` }}>
            {["code", "annotations"].map(t => (
              <button key={t} onClick={() => setTab(t)} style={{
                flex: 1, padding: "10px 0", background: "none", border: "none",
                borderBottom: tab === t ? `2px solid ${COLORS.accent}` : "2px solid transparent",
                color: tab === t ? COLORS.accent : COLORS.muted,
                fontSize: 12, fontWeight: 600, cursor: "pointer", textTransform: "uppercase",
                letterSpacing: 0.8,
              }}>{t}</button>
            ))}
          </div>

          <div style={{ flex: 1, overflow: "auto", padding: 14 }}>
            {tab === "code" ? (
              <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
                <div>
                  <Label>Label</Label>
                  <input value={draft.label} onChange={e => setDraft(d => ({ ...d, label: e.target.value }))}
                    style={inputStyle()} />
                </div>
                <div>
                  <Label>Language</Label>
                  <select value={draft.lang} onChange={e => setDraft(d => ({ ...d, lang: e.target.value }))}
                    style={inputStyle()}>
                    {LANGUAGES.map(l => <option key={l}>{l}</option>)}
                  </select>
                </div>
                <div>
                  <Label>Font Size</Label>
                  <input type="number" min={8} max={20} value={draft.fontSize}
                    onChange={e => setDraft(d => ({ ...d, fontSize: +e.target.value }))}
                    style={inputStyle()} />
                </div>
                <div>
                  <Label>Code</Label>
                  <textarea value={draft.code}
                    onChange={e => setDraft(d => ({ ...d, code: e.target.value }))}
                    rows={10} style={{ ...inputStyle(), fontFamily: FONTS.mono, fontSize: 11, resize: "vertical" }} />
                </div>
                <button onClick={addAnnotation} disabled={!pdfDoc} style={{
                  ...btnStyle(COLORS.accent, COLORS.accent, "#fff"),
                  width: "100%", padding: "10px 0", fontSize: 13, fontWeight: 700,
                  opacity: pdfDoc ? 1 : 0.4, cursor: pdfDoc ? "pointer" : "not-allowed",
                }}>
                  + Add to Page {currentPage}
                </button>

                {/* Edit selected */}
                {selectedAnn && (
                  <div style={{ borderTop: `1px solid ${COLORS.border}`, paddingTop: 12 }}>
                    <Label>Edit Selected: <span style={{ color: COLORS.accent }}>{selectedAnn.label}</span></Label>
                    <textarea value={selectedAnn.code}
                      onChange={e => updateAnnotation(selectedAnn.id, { code: e.target.value })}
                      rows={8} style={{ ...inputStyle(), fontFamily: FONTS.mono, fontSize: 11, resize: "vertical" }} />
                    <select value={selectedAnn.lang}
                      onChange={e => updateAnnotation(selectedAnn.id, { lang: e.target.value })}
                      style={inputStyle()}>
                      {LANGUAGES.map(l => <option key={l}>{l}</option>)}
                    </select>
                    <button onClick={() => removeAnnotation(selectedAnn.id)} style={{
                      ...btnStyle(COLORS.red, COLORS.red, "#fff"),
                      width: "100%", marginTop: 8, padding: "8px 0", fontSize: 12,
                    }}>🗑 Remove</button>
                  </div>
                )}
              </div>
            ) : (
              <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                {annotations.length === 0 ? (
                  <p style={{ color: COLORS.muted, fontSize: 12, textAlign: "center", marginTop: 40 }}>
                    No annotations yet.<br />Add code snippets from the Code tab.
                  </p>
                ) : annotations.map(a => (
                  <div key={a.id} onClick={() => { setSelected(a.id); setCurrentPage(a.page); }}
                    style={{
                      background: selected === a.id ? COLORS.accentGlow : COLORS.panel,
                      border: `1px solid ${selected === a.id ? COLORS.accent : COLORS.border}`,
                      borderRadius: 8, padding: "10px 12px", cursor: "pointer",
                    }}>
                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                      <span style={{ fontWeight: 600, fontSize: 13 }}>{a.label}</span>
                      <span style={{ fontSize: 10, color: COLORS.muted, background: COLORS.border, borderRadius: 4, padding: "2px 6px" }}>
                        p.{a.page} · {a.lang}
                      </span>
                    </div>
                    <pre style={{ margin: "6px 0 0", fontSize: 10, color: COLORS.muted, overflow: "hidden", maxHeight: 40, fontFamily: FONTS.mono }}>
                      {a.code.slice(0, 80)}…
                    </pre>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>

        {/* Center: PDF Viewer */}
        <div style={{ flex: 1, overflow: "auto", background: "#090b10", display: "flex", flexDirection: "column", alignItems: "center" }}>
          {/* Page nav */}
          {pdfDoc && (
            <div style={{
              position: "sticky", top: 0, zIndex: 10, background: "#090b10cc",
              backdropFilter: "blur(8px)", borderBottom: `1px solid ${COLORS.border}`,
              width: "100%", display: "flex", alignItems: "center", justifyContent: "center",
              gap: 12, padding: "8px 0",
            }}>
              <button onClick={() => setCurrentPage(p => Math.max(1, p - 1))} disabled={currentPage <= 1}
                style={navBtn()}>◀</button>
              <span style={{ fontSize: 13 }}>Page <b>{currentPage}</b> / {pageCount}</span>
              <button onClick={() => setCurrentPage(p => Math.min(pageCount, p + 1))} disabled={currentPage >= pageCount}
                style={navBtn()}>▶</button>
              <div style={{ width: 1, height: 20, background: COLORS.border }} />
              <button onClick={() => setScale(s => Math.max(0.5, s - 0.2))} style={navBtn()}>−</button>
              <span style={{ fontSize: 12, color: COLORS.muted }}>{Math.round(scale * 100)}%</span>
              <button onClick={() => setScale(s => Math.min(3, s + 0.2))} style={navBtn()}>+</button>
            </div>
          )}

          {!pdfDoc ? (
            <div style={{
              flex: 1, display: "flex", flexDirection: "column", alignItems: "center",
              justifyContent: "center", gap: 16, opacity: 0.5,
            }}>
              <div style={{ fontSize: 64 }}>📄</div>
              <p style={{ color: COLORS.muted, fontSize: 14 }}>Upload a PDF to start annotating</p>
            </div>
          ) : (
            <div style={{ position: "relative", margin: "24px auto", display: "inline-block" }}>
              <canvas ref={canvasRef} style={{ display: "block", borderRadius: 4, boxShadow: "0 8px 40px #0008" }} />

              {/* Annotation overlays */}
              {pageRendered && pageAnnotations.map(ann => (
                <div key={ann.id}
                  onMouseDown={e => startDrag(e, ann.id)}
                  onClick={e => { e.stopPropagation(); setSelected(ann.id); }}
                  style={{
                    position: "absolute",
                    left: ann.x, top: ann.y, width: ann.w, height: ann.h,
                    border: `1.5px solid ${selected === ann.id ? COLORS.accent : "#5c6ef850"}`,
                    borderRadius: 6,
                    background: "rgba(7,8,18,0.93)",
                    cursor: "move",
                    overflow: "hidden",
                    boxShadow: selected === ann.id ? `0 0 0 2px ${COLORS.accent}44, 0 4px 24px #0008` : "0 4px 16px #0006",
                    userSelect: "none",
                    resize: "both",
                  }}>
                  {/* Header */}
                  <div style={{
                    background: "#10121e", borderBottom: "1px solid #252836",
                    padding: "4px 10px", display: "flex", alignItems: "center", gap: 8,
                  }}>
                    <span style={{ width: 8, height: 8, borderRadius: "50%", background: COLORS.red, display: "inline-block" }} />
                    <span style={{ width: 8, height: 8, borderRadius: "50%", background: COLORS.amber, display: "inline-block" }} />
                    <span style={{ width: 8, height: 8, borderRadius: "50%", background: COLORS.green, display: "inline-block" }} />
                    <span style={{ fontSize: 10, color: COLORS.accent, fontWeight: 700, marginLeft: 4 }}>{ann.label}</span>
                    <span style={{ fontSize: 9, color: COLORS.muted, marginLeft: "auto" }}>{ann.lang}</span>
                  </div>
                  {/* Code */}
                  <div style={{
                    padding: "8px 10px", overflow: "auto", height: "calc(100% - 28px)",
                    fontFamily: FONTS.mono, fontSize: ann.fontSize || 12, lineHeight: 1.5,
                    color: COLORS.code,
                  }}>
                    <pre style={{ margin: 0, whiteSpace: "pre-wrap" }}
                      dangerouslySetInnerHTML={{ __html: highlight(ann.code, ann.lang) }} />
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

// Helpers
function btnStyle(bg, border, color = COLORS.text) {
  return {
    background: bg, border: `1px solid ${border}`, color, borderRadius: 7,
    padding: "6px 14px", fontSize: 12, fontWeight: 600, cursor: "pointer",
    display: "flex", alignItems: "center", gap: 6,
  };
}
function navBtn() {
  return {
    background: COLORS.panel, border: `1px solid ${COLORS.border}`, color: COLORS.text,
    borderRadius: 6, padding: "4px 12px", fontSize: 13, cursor: "pointer",
  };
}
function inputStyle() {
  return {
    width: "100%", background: COLORS.panel, border: `1px solid ${COLORS.border}`,
    borderRadius: 6, padding: "7px 10px", color: COLORS.text, fontSize: 12,
    outline: "none", boxSizing: "border-box",
  };
}
function Label({ children }) {
  return <div style={{ fontSize: 11, fontWeight: 600, color: COLORS.muted, marginBottom: 4, textTransform: "uppercase", letterSpacing: 0.6 }}>{children}</div>;
}
