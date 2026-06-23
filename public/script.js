// ==========================================
// CLIENT CONTROLLER: FETCH & FILE STREAMER
// ==========================================

const SAMPLE_MARKDOWN = `# 1. Introduction

This document specifies the software requirements for the **Virtual Office MVP** platform, designed to enable remote teams to collaborate seamlessly in a shared virtual 2D environment.

## 1.1 Purpose
The purpose of this specification is to define the functional and non-functional requirements of the Virtual Office application, which serves as a lightweight 2D workspace for small-sized teams (under 15 members).

## 1.2 Document Conventions
This document adheres to the standard formatting conventions for requirements documentation. 

* **Bold text** represents key terms or user actions.
* *Italic text* indicates references or titles of external packages.
* \`Monospaced text\` highlights source code symbols, file names, or commands.

# 2. Overall Description

The Virtual Office platform simulates a physical coworking space in a retro 2D pixel art style. 

## 2.1 Product Features
The core feature set of the MVP includes:

1. **Authentication & Spawning:** Simple lobby nickname submission.
2. **Multiplayer Movement Sync:** Real-time character position updates.
3. **Proximity-based WebRTC Chat:** Spatial audio calls based on Euclid distances.
4. **Private Zones:** Conference rooms that shield communication from outsiders.
5. **Interactive Objects:** Sharing note-taking canvas and streams via desk objects.

## 2.2 User Classes and Characteristics
The platform caters to three primary roles:

* **Developers:** Seeking casual quick chats without scheduled video links.
* **Designers:** Collaborating on screen drafts using embedded whiteboard tools.
* **Managers:** Holding standups or private boardroom reviews inside dedicated rooms.

# 3. System Features

This section details the functional features and criteria for the Virtual Office platform.

## 3.1 Feature: Proximity Voice Chat
Users can speak with teammates simply by walking up to them.

### 3.1.1 Feature ID & Priorities

| Feature ID | Feature Name | Description | Priority |
| :--- | :--- | :--- | :--- |
| REQ-01 | Proximity Check | Ticks every 200ms checking Euclid distances | High |
| REQ-02 | WebRTC Offer | Automatically creates RTC offer for nearby players | High |
| REQ-03 | Spatial Audio | Sets volume in proportion to proximity distance | Medium |

### 3.1.2 Functional Requirements
- When distance $d \\le 150\\text{ pixels}$ and both are in public zones, execute P2P connection.
- When distance $d > 150\\text{ pixels}$ or zones mismatch, disconnect.

## 3.2 Feature: Synced Interactive Notepad
Desks serve as portals to collaborative team assets.

\`\`\`javascript
// Example client sync trigger for shared notepad
socket.emit('edit-note', textarea.value);
\`\`\`
- Users press **E** near desks to open the note editor modal.
- Text modifications are debounced by 400ms and synced to all participants.
`;

// DOM Elements
const docTitleInput = document.getElementById('doc-title');
const docSubtitleInput = document.getElementById('doc-subtitle');
const docVersionInput = document.getElementById('doc-version');
const docAuthorInput = document.getElementById('doc-author');
const docDateInput = document.getElementById('doc-date');
const markdownEditor = document.getElementById('markdown-editor');

// Checkbox Elements
const langEnCheckbox = document.getElementById('lang-en');
const langViCheckbox = document.getElementById('lang-vi');

// Tab switcher & panes
const tabEditorBtn = document.getElementById('tab-editor-btn');
const tabUploadBtn = document.getElementById('tab-upload-btn');
const paneEditor = document.getElementById('pane-editor');
const paneUpload = document.getElementById('pane-upload');

// Drag and drop elements
const uploadZone = document.getElementById('upload-zone');
const fileInput = document.getElementById('file-input');
const filesContainer = document.getElementById('files-container');
const filesList = document.getElementById('files-list');
const fileCount = document.getElementById('file-count');
const clearFilesBtn = document.getElementById('clear-files-btn');

const compileBtn = document.getElementById('compile-btn');
const loadSampleBtn = document.getElementById('load-sample-btn');
const loadingOverlay = document.getElementById('loading-overlay');
const toast = document.getElementById('toast');
const toastMessage = document.getElementById('toast-message');

// State Manager
let currentTab = 'editor'; // 'editor' or 'upload'
let selectedFiles = []; // Holds objects: { name, size, content }

// ==========================================
// TAB SWITCHING LOGIC
// ==========================================
tabEditorBtn.addEventListener('click', () => switchTab('editor'));
tabUploadBtn.addEventListener('click', () => switchTab('upload'));

function switchTab(tabName) {
  currentTab = tabName;
  if (tabName === 'editor') {
    tabEditorBtn.classList.add('active');
    tabUploadBtn.classList.remove('active');
    paneEditor.classList.add('active');
    paneUpload.classList.remove('active');
  } else {
    tabUploadBtn.classList.add('active');
    tabEditorBtn.classList.remove('active');
    paneUpload.classList.add('active');
    paneEditor.classList.remove('active');
  }
}

// Load Sample Markdown
loadSampleBtn.addEventListener('click', () => {
  switchTab('editor');
  markdownEditor.value = SAMPLE_MARKDOWN;
  showToast("Sample markdown template loaded successfully!");
});

// ==========================================
// DRAG & DROP FILE MANAGEMENT
// ==========================================
uploadZone.addEventListener('click', () => fileInput.click());

fileInput.addEventListener('change', (e) => {
  if (e.target.files.length > 0) {
    handleFilesSelected(e.target.files);
  }
  fileInput.value = ''; // Reset uploader
});

uploadZone.addEventListener('dragover', (e) => {
  e.preventDefault();
  uploadZone.classList.add('dragover');
});

uploadZone.addEventListener('dragleave', () => {
  uploadZone.classList.remove('dragover');
});

uploadZone.addEventListener('drop', (e) => {
  e.preventDefault();
  uploadZone.classList.remove('dragover');
  if (e.dataTransfer.files.length > 0) {
    handleFilesSelected(e.dataTransfer.files);
  }
});

clearFilesBtn.addEventListener('click', () => {
  selectedFiles = [];
  renderFiles();
  showToast("Cleared all selected files.");
});

async function handleFilesSelected(files) {
  const mdFiles = Array.from(files).filter(f => f.name.toLowerCase().endsWith('.md'));
  if (mdFiles.length === 0) {
    alert("Please select valid Markdown (.md) files!");
    return;
  }
  
  for (const file of mdFiles) {
    // Check for duplicates
    if (selectedFiles.some(f => f.name === file.name)) {
      continue;
    }
    
    try {
      const content = await readFileAsText(file);
      selectedFiles.push({
        name: file.name,
        size: file.size,
        content: content
      });
    } catch (err) {
      console.error(`Error reading file ${file.name}:`, err);
    }
  }
  renderFiles();
}

function readFileAsText(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = (e) => resolve(e.target.result);
    reader.onerror = (e) => reject(e);
    reader.readAsText(file);
  });
}

function renderFiles() {
  if (selectedFiles.length === 0) {
    filesContainer.classList.add('hidden');
    fileCount.innerText = "0";
    return;
  }
  
  filesContainer.classList.remove('hidden');
  fileCount.innerText = selectedFiles.length;
  filesList.innerHTML = '';
  
  selectedFiles.forEach((file, index) => {
    const li = document.createElement('li');
    li.className = 'file-item';
    
    const kbSize = (file.size / 1024).toFixed(1) + ' KB';
    
    li.innerHTML = `
      <div class="file-info">
        <i class="fa-solid fa-file-lines file-icon"></i>
        <div>
          <div class="file-name" title="${file.name}">${file.name}</div>
          <div class="file-size">${kbSize}</div>
        </div>
      </div>
      <div class="file-actions">
        <button class="sort-btn" onclick="moveFile(${index}, -1)" ${index === 0 ? 'disabled style="opacity:0.2;cursor:default;"' : ''} title="Move Up">
          <i class="fa-solid fa-chevron-up"></i>
        </button>
        <button class="sort-btn" onclick="moveFile(${index}, 1)" ${index === selectedFiles.length - 1 ? 'disabled style="opacity:0.2;cursor:default;"' : ''} title="Move Down">
          <i class="fa-solid fa-chevron-down"></i>
        </button>
        <button class="remove-btn" onclick="removeFile(${index})" title="Remove File">
          <i class="fa-solid fa-xmark"></i>
        </button>
      </div>
    `;
    filesList.appendChild(li);
  });
}

// Sort/Move handlers bound to window context
window.moveFile = (index, direction) => {
  const targetIndex = index + direction;
  if (targetIndex < 0 || targetIndex >= selectedFiles.length) return;
  
  const temp = selectedFiles[index];
  selectedFiles[index] = selectedFiles[targetIndex];
  selectedFiles[targetIndex] = temp;
  
  renderFiles();
};

window.removeFile = (index) => {
  selectedFiles.splice(index, 1);
  renderFiles();
};

// ==========================================
// COMPILATION & SUBMISSION PIPELINE
// ==========================================
compileBtn.addEventListener('click', async () => {
  // 1. Validate Language Selection
  const enChecked = langEnCheckbox.checked;
  const viChecked = langViCheckbox.checked;
  
  if (!enChecked && !viChecked) {
    alert("Please check at least one Export Language (English or Vietnamese)!");
    return;
  }

  // 2. Resolve Markdown Content
  let markdownText = "";
  if (currentTab === 'editor') {
    markdownText = markdownEditor.value.trim();
    if (!markdownText) {
      alert("Please write or paste some Markdown content first!");
      return;
    }
  } else {
    if (selectedFiles.length === 0) {
      alert("Please select or drop at least one Markdown (.md) file first!");
      return;
    }
    // Concatenate files sequentially with page breaks
    markdownText = selectedFiles.map(f => f.content).join("\n\n");
  }

  // 3. Compile Options & Trigger Download
  const docMetadata = {
    title: docTitleInput.value.trim(),
    subtitle: docSubtitleInput.value.trim(),
    version: docVersionInput.value.trim(),
    author: docAuthorInput.value.trim(),
    date: docDateInput.value.trim(),
    markdown: markdownText
  };

  loadingOverlay.classList.remove('hidden');

  try {
    if (enChecked) {
      await fetchAndDownloadDocument(docMetadata, 'en');
    }
    if (viChecked) {
      await fetchAndDownloadDocument(docMetadata, 'vi');
    }
    showToast("Documents compiled successfully!");
  } catch (err) {
    console.error('[Compilation Error]', err);
    alert(`[Compilation Error] Failed to compile document: ${err.message}`);
  } finally {
    loadingOverlay.classList.add('hidden');
  }
});

async function fetchAndDownloadDocument(meta, lang) {
  const payload = {
    ...meta,
    language: lang,
    output: `srs_document_${lang}.docx`
  };

  const response = await fetch('/api/compile', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json'
    },
    body: JSON.stringify(payload)
  });

  if (!response.ok) {
    const errData = await response.json().catch(() => ({}));
    throw new Error(errData.message || `HTTP Status Code ${response.status}`);
  }

  const blob = await response.blob();
  const url = window.URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  
  // Format dynamic filename
  const baseName = payload.title.toLowerCase().replace(/[^a-z0-9]+/g, '_');
  const filename = `${baseName}_srs_${lang}.docx`;
  
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  
  // Cleanup
  document.body.removeChild(a);
  window.URL.revokeObjectURL(url);
}

// Toast Helper
function showToast(message) {
  toastMessage.innerText = message;
  toast.classList.remove('hidden');
  
  setTimeout(() => {
    toast.classList.add('hidden');
  }, 4000);
}

// ==========================================
// SIDEBAR RESIZER DRAG LOGIC
// ==========================================
(function initResizer() {
  const resizer = document.getElementById('sidebar-resizer');
  const sidebar = document.querySelector('.metadata-sidebar');

  if (resizer && sidebar) {
    let isResizing = false;

    resizer.addEventListener('mousedown', (e) => {
      isResizing = true;
      resizer.classList.add('resizing');
      document.body.style.cursor = 'col-resize';
      document.body.style.userSelect = 'none';
      e.preventDefault();
    });

    document.addEventListener('mousemove', (e) => {
      if (!isResizing) return;
      
      const containerRect = sidebar.parentElement.getBoundingClientRect();
      const newWidth = e.clientX - containerRect.left;
      
      const minWidth = 260;
      const maxWidth = 550;
      
      if (newWidth >= minWidth && newWidth <= maxWidth) {
        sidebar.style.width = `${newWidth}px`;
      }
    });

    document.addEventListener('mouseup', () => {
      if (isResizing) {
        isResizing = false;
        resizer.classList.remove('resizing');
        document.body.style.cursor = '';
        document.body.style.userSelect = '';
      }
    });
  }
})();

