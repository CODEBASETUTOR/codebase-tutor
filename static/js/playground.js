/**
 * Interactive Code Editor & Multi-Language Execution Engine for CodeBase Tutor.
 * - Uses Monaco Editor when CDN is reachable, with automatic textarea fallback.
 * - Python: Real backend execution via /api/execute
 * - JavaScript: Real isolated Web Worker execution with timeout protection
 * - HTML & CSS: Real live rendering inside a sandboxed iframe
 * - Java / C / C++: Clearly labeled Simulated Output mode (no compiler attached)
 */

(function () {
  "use strict";

  const DEFAULT_SNIPPETS = {
    python: `# Python 3 Live Sandbox
def fibonacci(n):
    seq = [0, 1]
    while len(seq) < n:
        seq.append(seq[-1] + seq[-2])
    return seq[:n]

print("Welcome to CodeBase Tutor Python!")
print("First 8 Fibonacci numbers:", fibonacci(8))
`,
    javascript: `// JavaScript Live Browser Sandbox
const topics = ["Variables", "Loops", "Functions", "Async/Await"];
console.log("Learning JavaScript on CodeBase Tutor!");
topics.forEach((topic, idx) => {
  console.log(\`\${idx + 1}. Mastered \${topic}\`);
});
`,
    html: `<!DOCTYPE html>
<html>
<head>
  <style>
    body {
      margin: 0;
      min-height: 100vh;
      display: grid;
      place-items: center;
      font-family: system-ui, sans-serif;
      background: linear-gradient(135deg, #0b1124, #3b0764);
      color: #f8fafc;
    }
    .card {
      background: rgba(255, 255, 255, 0.1);
      backdrop-filter: blur(12px);
      border: 1px solid rgba(196, 181, 253, 0.35);
      border-radius: 16px;
      padding: 24px 30px;
      text-align: center;
      max-width: 320px;
    }
    .btn {
      margin-top: 12px;
      padding: 9px 18px;
      border-radius: 10px;
      border: none;
      background: #8b5cf6;
      color: white;
      font-weight: 600;
      cursor: pointer;
    }
  </style>
</head>
<body>
  <div class="card">
    <h2>Live HTML &amp; CSS</h2>
    <p>Edit this code and click Run Code to see instant updates.</p>
    <button class="btn" onclick="this.textContent='Clicked!'">Click Me</button>
  </div>
</body>
</html>
`,
    java: `// Simulated Java Preview (Compiler not attached in browser demo)
public class Main {
    public static void main(String[] args) {
        System.out.println("Hello from Java on CodeBase Tutor!");
        System.out.println("Object-Oriented Programming Ready.");
    }
}
`,
    c: `// Simulated C Preview (Compiler not attached in browser demo)
#include <stdio.h>

int main(void) {
    printf("Hello from C Programming!\\n");
    printf("Pointers and memory mastery start here.\\n");
    return 0;
}
`,
    cpp: `// Simulated C++ Preview (Compiler not attached in browser demo)
#include <iostream>

int main() {
    std::cout << "Hello from Modern C++!" << std::endl;
    std::cout << "STL Vectors & Templates Ready." << std::endl;
    return 0;
}
`,
  };

  const MONACO_LANG_MAP = {
    python: "python",
    javascript: "javascript",
    html: "html",
    java: "java",
    c: "c",
    cpp: "cpp",
  };

  const languageSelect = document.getElementById("languageSelect");
  const fallbackEditor = document.getElementById("fallbackEditor");
  const editorWrapper = document.getElementById("editorWrapper");
  const runBtn = document.getElementById("runCodeBtn");
  const resetBtn = document.getElementById("resetCodeBtn");
  const clearBtn = document.getElementById("clearConsoleBtn");
  const consoleOutput = document.getElementById("consoleOutput");
  const htmlPreviewFrame = document.getElementById("htmlPreviewFrame");
  const outputPanelTitle = document.getElementById("outputPanelTitle");
  const execMeta = document.getElementById("execMeta");
  const modeBadge = document.getElementById("executionModeBadge");
  const simulatedNotice = document.getElementById("simulatedNotice");

  if (!languageSelect || !fallbackEditor) return;

  const starterCodeRaw = JSON.parse(
    document.getElementById("starterCodeData")?.textContent || "null"
  );
  const initialLang = JSON.parse(
    document.getElementById("initialLangData")?.textContent || '"python"'
  );

  let currentLang = initialLang || "python";
  let monacoEditor = null;
  let initialStarterForLang = starterCodeRaw || DEFAULT_SNIPPETS[currentLang];

  function getCode() {
    return monacoEditor ? monacoEditor.getValue() : fallbackEditor.value;
  }

  function setCode(value) {
    fallbackEditor.value = value;
    if (monacoEditor) {
      monacoEditor.setValue(value);
    }
  }

  function updateLanguageUI(lang) {
    currentLang = lang;
    const isSimulated = ["java", "c", "cpp"].includes(lang);
    const isHtml = lang === "html";

    if (simulatedNotice) {
      simulatedNotice.style.display = isSimulated ? "flex" : "none";
    }
    if (modeBadge) {
      if (isSimulated) {
        modeBadge.className = "badge badge-simulated";
        modeBadge.textContent = "Simulated Output";
      } else if (isHtml) {
        modeBadge.className = "badge badge-live";
        modeBadge.textContent = "Live HTML/CSS Preview";
      } else {
        modeBadge.className = "badge badge-live";
        modeBadge.textContent = "Live Execution";
      }
    }

    if (isHtml) {
      outputPanelTitle.textContent = "Live Browser Preview";
      consoleOutput.style.display = "none";
      htmlPreviewFrame.style.display = "block";
    } else {
      outputPanelTitle.textContent = isSimulated ? "Simulated Console" : "Console Output";
      htmlPreviewFrame.style.display = "none";
      consoleOutput.style.display = "block";
    }

    if (monacoEditor && window.monaco) {
      window.monaco.editor.setModelLanguage(
        monacoEditor.getModel(),
        MONACO_LANG_MAP[lang] || "plaintext"
      );
    }
  }

  // Initialize editor with starter code
  setCode(initialStarterForLang);
  updateLanguageUI(currentLang);

  // Attempt loading Monaco Editor gracefully
  if (typeof window.require === "function") {
    try {
      window.require.config({
        paths: { vs: "https://cdn.jsdelivr.net/npm/monaco-editor@0.52.2/min/vs" },
      });
      window.require(["vs/editor/editor.main"], () => {
        const currentVal = fallbackEditor.value;
        fallbackEditor.style.display = "none";
        const monacoMount = document.createElement("div");
        monacoMount.style.width = "100%";
        monacoMount.style.height = "100%";
        editorWrapper.appendChild(monacoMount);

        monacoEditor = window.monaco.editor.create(monacoMount, {
          value: currentVal,
          language: MONACO_LANG_MAP[currentLang] || "python",
          theme: "vs-dark",
          automaticLayout: true,
          minimap: { enabled: false },
          fontSize: 14,
          fontFamily: "'JetBrains Mono', monospace",
          padding: { top: 12 },
          scrollBeyondLastLine: false,
        });
      });
    } catch (_err) {
      // Keep fallbackEditor active
    }
  }

  languageSelect.addEventListener("change", () => {
    const newLang = languageSelect.value;
    initialStarterForLang = DEFAULT_SNIPPETS[newLang] || "";
    setCode(initialStarterForLang);
    updateLanguageUI(newLang);
    consoleOutput.classList.remove("console-error");
    consoleOutput.textContent = 'Click "Run Code" to execute your program...';
    execMeta.textContent = "Ready";
  });

  resetBtn.addEventListener("click", () => {
    setCode(DEFAULT_SNIPPETS[currentLang] || "");
    execMeta.textContent = "Reset";
    if (currentLang === "html") {
      htmlPreviewFrame.srcdoc = "";
    } else {
      consoleOutput.classList.remove("console-error");
      consoleOutput.textContent = "Code reset to starter template.";
    }
  });

  clearBtn.addEventListener("click", () => {
    consoleOutput.classList.remove("console-error");
    consoleOutput.textContent = "";
    htmlPreviewFrame.srcdoc = "";
    execMeta.textContent = "Cleared";
  });

  runBtn.addEventListener("click", async () => {
    const code = getCode();
    consoleOutput.classList.remove("console-error");

    if (currentLang === "python") {
      await runPythonBackend(code);
    } else if (currentLang === "javascript") {
      await runJavaScriptWorker(code);
      recordClientPractice("javascript", "live");
    } else if (currentLang === "html") {
      htmlPreviewFrame.srcdoc = code;
      execMeta.textContent = "Rendered live";
      recordClientPractice("html", "live-preview");
    } else {
      runSimulatedCompiledLanguage(currentLang, code);
      recordClientPractice(currentLang, "simulated");
    }
  });

  async function runPythonBackend(code) {
    runBtn.disabled = true;
    execMeta.textContent = "Running Python...";
    consoleOutput.textContent = "Executing in Python sandbox...";

    try {
      const res = await fetch("/api/execute", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ language: "python", code }),
      });
      const data = await res.json();
      execMeta.textContent = `${data.elapsed_ms ?? 0} ms`;

      if (data.stderr) {
        consoleOutput.classList.add("console-error");
        consoleOutput.textContent = (data.stdout ? data.stdout + "\n" : "") + data.stderr;
      } else {
        consoleOutput.textContent = data.stdout || "(Program finished with no console output)";
      }
    } catch (_err) {
      consoleOutput.classList.add("console-error");
      consoleOutput.textContent = "Error communicating with Python execution server.";
      execMeta.textContent = "Error";
    } finally {
      runBtn.disabled = false;
    }
  }

  function runJavaScriptWorker(code) {
    return new Promise((resolve) => {
      execMeta.textContent = "Running JS...";
      consoleOutput.textContent = "";
      const start = performance.now();

      const workerSource = `
        self.onmessage = function(e) {
          const logs = [];
          const formatArg = (v) => {
            if (typeof v === 'object' && v !== null) {
              try { return JSON.stringify(v); } catch(_) { return String(v); }
            }
            return String(v);
          };
          const console = {
            log: (...args) => logs.push(args.map(formatArg).join(' ')),
            info: (...args) => logs.push(args.map(formatArg).join(' ')),
            warn: (...args) => logs.push('[WARN] ' + args.map(formatArg).join(' ')),
            error: (...args) => logs.push('[ERR] ' + args.map(formatArg).join(' '))
          };
          try {
            const fn = new Function('console', e.data);
            fn(console);
            setTimeout(() => self.postMessage({ ok: true, output: logs.join('\\n') }), 25);
          } catch (err) {
            self.postMessage({ ok: false, output: logs.join('\\n'), error: err.toString() });
          }
        };
      `;

      const blob = new Blob([workerSource], { type: "application/javascript" });
      const workerUrl = URL.createObjectURL(blob);
      const worker = new Worker(workerUrl);

      const timeoutId = setTimeout(() => {
        worker.terminate();
        URL.revokeObjectURL(workerUrl);
        consoleOutput.classList.add("console-error");
        consoleOutput.textContent = "Execution timed out after 2.5 seconds (check for infinite loops).";
        execMeta.textContent = "Timed out";
        resolve();
      }, 2500);

      worker.onmessage = (evt) => {
        clearTimeout(timeoutId);
        worker.terminate();
        URL.revokeObjectURL(workerUrl);
        const elapsed = Math.round(performance.now() - start);
        execMeta.textContent = `${elapsed} ms`;
        if (!evt.data.ok) {
          consoleOutput.classList.add("console-error");
          consoleOutput.textContent =
            (evt.data.output ? evt.data.output + "\n" : "") + evt.data.error;
        } else {
          consoleOutput.textContent =
            evt.data.output || "(Program finished with no console output)";
        }
        resolve();
      };

      worker.postMessage(code);
    });
  }

  function runSimulatedCompiledLanguage(lang, code) {
    // Transparently extract simple literal print statements for preview without claiming real compilation
    const lines = [];
    if (lang === "java") {
      const matches = code.matchAll(/System\.out\.println\s*\(\s*"([^"]*)"\s*\)\s*;/g);
      for (const m of matches) lines.push(m[1]);
    } else if (lang === "c") {
      const matches = code.matchAll(/printf\s*\(\s*"([^"]*)"/g);
      for (const m of matches) lines.push(m[1].replace(/\\n/g, ""));
    } else if (lang === "cpp") {
      const matches = code.matchAll(/std::cout\s*<<\s*"([^"]*)"/g);
      for (const m of matches) lines.push(m[1]);
    }

    execMeta.textContent = "Simulated";
    const header = `[SIMULATED ${lang.toUpperCase()} OUTPUT — Not compiled on server]\n--------------------------------------------------\n`;
    if (lines.length > 0) {
      consoleOutput.textContent = header + lines.join("\n");
    } else {
      consoleOutput.textContent =
        header +
        "No literal print statements detected. Switch to Python, JavaScript, or HTML/CSS for full live execution.";
    }
  }

  function recordClientPractice(language, mode) {
    fetch("/api/practice/record", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ language, mode }),
    }).catch(() => {});
  }
})();
