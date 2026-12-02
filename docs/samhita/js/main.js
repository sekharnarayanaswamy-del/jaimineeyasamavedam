// Jaimineeya Samavedam Website JavaScript
// Deterministic Navigation System v2.1

document.addEventListener('DOMContentLoaded', function() {
    console.log("[JS] Jaimineeya Website Loaded");

    // Centralized Scroll Handler
    const scrollToTarget = (targetId, smooth = true) => {
        if (!targetId) return;
        
        // Clean hash (strip #)
        const id = targetId.startsWith('#') ? targetId.substring(1) : targetId;
        const element = document.getElementById(id);
        
        if (element) {
            console.log("[Scroll] Navigating to:", id);
            
            // Fixed header offset (adjust based on CSS)
            const headerOffset = 100;
            const elementPosition = element.getBoundingClientRect().top;
            const offsetPosition = elementPosition + window.pageYOffset - headerOffset;

            window.scrollTo({
                top: offsetPosition,
                behavior: smooth ? 'smooth' : 'auto'
            });
            
            return true;
        }
        console.warn("[Scroll] Target not found:", id);
        return false;
    };

    // 1. Handle Initial Load Scroll (Deterministic Wait)
    window.addEventListener('load', () => {
        if (window.location.hash) {
            console.log("[Load] Initial hash detected:", window.location.hash);
            // Wait for Sanskrit web fonts and layout to finish settling
            setTimeout(() => {
                scrollToTarget(window.location.hash, false);
            }, 200);
        }
    });

    // 2. Handle Hash Changes (Link clicks, History)
    window.addEventListener('hashchange', () => {
        console.log("[HashChange] New hash:", window.location.hash);
        scrollToTarget(window.location.hash, true);
    });

    // 3. Smooth scroll for ALL internal links
    document.querySelectorAll('a[href^="#"]').forEach(anchor => {
        anchor.addEventListener('click', function(e) {
            const hash = this.getAttribute('href');
            if (hash === '#') return;
            
            e.preventDefault();
            // Update hash which triggers hashchange listener
            if (window.location.hash === hash) {
                // Manually trigger if hash is identical
                scrollToTarget(hash, true);
            } else {
                window.location.hash = hash;
            }
        });
    });

    // 4. Parva Map for Jump resolution
    const parvaMap = {};
    document.querySelectorAll('.parva-link').forEach(link => {
        const href = link.getAttribute('href') || '';
        const ssMatch = href.match(/kandah[/]([^/]+)[/]/);
        if (ssMatch) {
            const displayNum = parseInt(link.textContent.trim());
            if (!isNaN(displayNum)) {
                parvaMap[displayNum] = ssMatch[1];
            }
        }
    });

    // 5. Consolidated Navigation Logic (Deterministic P.K.S Resolution)
    window.resolveJump = (val, smooth = true) => {
        if (!val) return;
        
        console.log("[Navigation] Resolving reference:", val);
        const parts = val.split('.');
        
        // Resolve prefix based on current depth
        const path = window.location.pathname;
        let depth = 0;
        if (path.includes('/kandah/')) depth = 2;
        else if (path.includes('/classification/') || path.includes('/vargeekaran/')) depth = 1;
        const prefix = '../'.repeat(depth);

        if (parts.length >= 2) {
            const parvaNum = parseInt(parts[0]);
            
            // Site-aware prefix resolution (Handles Samhita vs Aaranam cross-links)
            let sitePrefix = "";
            const currentPath = window.location.pathname;
            
            // Only switch sites if the parvaNum is NOT in our local parvaMap
            if (!parvaMap[parvaNum]) {
                if (parvaNum <= 6 && currentPath.includes('/aaranam/')) {
                    sitePrefix = "../samhita/";
                } else if (parvaNum > 6 && currentPath.includes('/samhita/')) {
                    sitePrefix = "../aaranam/";
                }
            }

            const parvaId = parvaMap[parvaNum] || `supersection_${parts[0]}`;
            const kandahId = parts[1];
            
            // Deterministic hash: point to specific Samam Sequence ID (#sama-N)
            const targetHash = parts.length === 3 ? `#sama-${parts[2]}` : "";
            const targetPage = `kandah/${parvaId}/${kandahId}.html`;
            const currentPage = window.location.pathname;
            
            console.log("[Navigation] Target determined:", prefix + sitePrefix + targetPage + targetHash);

            if (currentPage.endsWith(targetPage) || currentPage.includes('/' + targetPage)) {
                // Same file: Just scroll
                if (window.location.hash === targetHash) scrollToTarget(targetHash, true);
                else window.location.hash = targetHash;
            } else {
                // Different file: Redirect
                window.location.assign(prefix + sitePrefix + targetPage + targetHash);
            }
            return true;
        }
        return false;
    };

    // Link Jump Box to Consolidated Logic
    const jumpInput = document.getElementById('sidebar-jump');
    const handleJump = () => {
        const val = jumpInput ? jumpInput.value.trim() : '';
        window.resolveJump(val, true);
    };

    // 6. Sidebar Highlighting (Intersection Observer)
    const observerOptions = {
        root: null,
        rootMargin: '-100px 0px -70% 0px',
        threshold: 0
    };

    const observer = new IntersectionObserver((entries) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                const samaStart = entry.target.getAttribute('data-sama-start');
                if (samaStart) {
                    document.querySelectorAll('.nav-links a.active, .jump-links a.active').forEach(l => {
                        l.classList.remove('active');
                    });
                    
                    const links = document.querySelectorAll(`.nav-links a[href="#sama-${samaStart}"], .jump-links a[href="#sama-${samaStart}"]`);
                    links.forEach(l => {
                        l.classList.add('active');
                    });
                }
            }
        });
    }, observerOptions);

    document.querySelectorAll('.sama-entry').forEach(el => observer.observe(el));

    if (jumpInput) {
        jumpInput.addEventListener('keypress', function(e) {
            if (e.key === 'Enter') handleJump();
        });
    }

    // Search Interactivity (Standard)
    const searchModal = document.getElementById('search-modal');
    const searchOverlay = document.getElementById('search-overlay');
    const searchInput = document.getElementById('search-input');
    const searchClose = document.getElementById('search-close');
    const searchResults = document.getElementById('search-results');
    const searchBtn = document.querySelector('.search-btn');
    let searchIndex = null;
    
    const loadSearchIndex = () => {
        if (typeof SEARCH_INDEX !== 'undefined') {
            searchIndex = SEARCH_INDEX;
            if (searchResults) searchResults.innerHTML = '';
        } else {
            if (searchResults) searchResults.innerHTML = '<div class="search-no-results"><div class="icon">⚠️</div>Could not load search index.</div>';
        }
    };
    
    const openSearchModal = () => {
        if (searchModal) {
            searchModal.classList.add('active');
            searchOverlay.classList.add('active');
            if (searchInput) searchInput.focus();
            if (!searchIndex) loadSearchIndex();
        }
    };
    
    const closeSearchModal = () => {
        if (searchModal) searchModal.classList.remove('active');
        if (searchOverlay) searchOverlay.classList.remove('active');
    };
    
    if (searchClose) searchClose.addEventListener('click', closeSearchModal);
    if (searchOverlay) searchOverlay.addEventListener('click', closeSearchModal);
    
    document.addEventListener('keydown', function(e) {
        if (e.key === 'Escape') closeSearchModal();
        if (e.key === '/' && !e.ctrlKey && !e.metaKey && document.activeElement.tagName !== 'INPUT') {
            e.preventDefault();
            openSearchModal();
        }
    });
    
    if (searchBtn) {
        searchBtn.addEventListener('click', function(e) {
            e.preventDefault();
            openSearchModal();
        });
    }
    
    document.querySelectorAll('.top-nav a').forEach(link => {
        if (link.textContent.includes('Search') || link.textContent.includes('अन्वेषणम्')) {
            link.addEventListener('click', function(e) {
                e.preventDefault();
                openSearchModal();
            });
        }
    });
    
    // Detect current page depth for relative path resolution
    const path = window.location.pathname;
    let depth = 0;
    if (path.includes('/kandah/')) depth = 2;
    else if (path.includes('/classification/') || path.includes('/vargeekaran/')) depth = 1;
    const depthPrefix = '../'.repeat(depth);
    
    const highlightText = (text, query, devanagariQuery) => {
        if (!text) return text;
        if (!query && !devanagariQuery) return text;
    
        // Filler regex: skip virama, accents, dandas, whitespace, swara labels, HTML tags
        const FILLER = /[\u094D\u0951-\u0957\u0964\u0965\u1CD0-\u1CFF\s]|\([^)]*\)|<[^>]+>/;
        const fillerPat = "(?:" + FILLER.source + ")*";
    
        // Vowel-matra equivalence for cross-script highlighting
        const vowelMap = new Map([
            ["\u0905", "(?:\u0905|\u093E)?"],
            ["\u0906", "(?:\u0906|\u093E)"],
            ["\u0907", "(?:\u0907|\u093F)"],
            ["\u0908", "(?:\u0908|\u0940)"],
            ["\u0909", "(?:\u0909|\u0941)"],
            ["\u090A", "(?:\u090A|\u0942)"],
            ["\u090B", "(?:\u090B|\u0943)"],
            ["\u090F", "(?:\u090F|\u0947)"],
            ["\u0910", "(?:\u0910|\u0948)"],
            ["\u0913", "(?:\u0913|\u094B)"],
            ["\u0914", "(?:\u0914|\u094C)"],
        ]);
    
        const createPermissiveRegex = (q) => {
            if (!q) return null;
            const baseQ = q.replace(/\([^)]*\)/g, "").replace(/[\u0951-\u0957\u1CD0-\u1CFF\u0964\u0965\s]/g, "").trim();
            if (!baseQ) return null;
            const pattern = baseQ.split("").map(char => {
                const vm = vowelMap.get(char);
                if (vm) return vm + fillerPat;
                const escaped = char.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
                return escaped + fillerPat;
            }).join("");
            return new RegExp(pattern, "gi");
        };
    
        const isDevanagariField = /[\u0900-\u097F]/.test(text);
        const effectiveQuery = (isDevanagariField && devanagariQuery) ? devanagariQuery : query;
    
        const regex = createPermissiveRegex(effectiveQuery);
        if (!regex) return text;
    
        return text.replace(regex, (match) => "<mark>" + match + "</mark>");
    };

    const latinToDevanagari = (text) => {
        const mapping = {
            'aa': 'आ', 'ee': 'ई', 'oo': 'ऊ', 'ai': 'ऐ', 'au': 'औ', 'ri': 'ऋ', 'rii': 'ॠ',
            'kh': 'ख', 'gh': 'घ', 'ch': 'च', 'chh': 'छ', 'jh': 'झ', 'th': 'थ', 'dh': 'ध',
            'ph': 'फ', 'bh': 'भ', 'sh': 'श', 'ng': 'ङ', 'nj': 'ञ', 'nn': 'ण',
            'a': 'अ', 'i': 'इ', 'u': 'उ', 'e': 'ए', 'o': 'ओ',
            'k': 'क', 'g': 'ग', 'c': 'च', 'j': 'ज', 't': 'त', 'd': 'द', 'n': 'न',
            'p': 'प', 'b': 'ब', 'm': 'म', 'y': 'य', 'r': 'र', 'l': 'ल', 'v': 'व', 'w': 'व', 's': 'स', 'h': 'ह',
            '.': '।', '|': '॥'
        };
        let result = text.toLowerCase();
        for (const [k, v] of Object.entries(mapping).sort((a, b) => b[0].length - a[0].length)) {
            result = result.replaceAll(k, v);
        }
        return result;
    };

    const performSearch = (query, callIsLatin, callDevanagariQuery) => {
        if (!query || query.length < 2 || !searchIndex) return [];
        const q = query.toLowerCase().trim();
        const results = [];

        const isLatin = callIsLatin !== undefined ? callIsLatin : (/[a-z]/.test(q) && !/[\u0900-\u097F]/.test(q));

        const normalizeLatin = (text) => {
            if (!text) return "";
            const map = {
                'aa': 'a', 'ee': 'i', 'oo': 'u', 'ii': 'i', 'uu': 'u',
                'kh': 'k', 'gh': 'g', 'ch': 'c', 'jh': 'j', 'th': 't', 'dh': 'd', 'ph': 'p', 'bh': 'b',
                'sh': 's', 'z': 's', 'w': 'v', 'ñ': 'n', 'ṅ': 'n', 'ṇ': 'n', 'ś': 's', 'ṣ': 's',
                'ā': 'a', 'ī': 'i', 'ū': 'u', 'ṛ': 'r', 'ṭ': 't', 'ḍ': 'd', 'ḥ': 'h', 'ṃ': 'n', 'ṁ': 'n'
            };
            let result = text.toLowerCase().replace(/[^a-z]/g, '');
            for (const [k, v] of Object.entries(map)) {
                result = result.replaceAll(k, v);
            }
            return result;
        };

        // Use the passed devanagariQuery if provided, otherwise compute it
        const devanagariQuery = callDevanagariQuery !== undefined ? callDevanagariQuery : (isLatin ? latinToDevanagari(q) : null);

        for (const entry of searchIndex) {
            let score = 0;
            let matchedFields = [];
            
            const checkField = (text, fieldScore, fieldName, displayHtml) => {
                if (!text) return;
                // Remove spaces for comparison
                const wsRegex = /\s+/g;
                const textNoSpaces = text.replace(wsRegex, '');
                const qNoSpaces = q.replace(wsRegex, '');
                
                // Check exact match
                if (textNoSpaces.toLowerCase().includes(qNoSpaces)) {
                    score += fieldScore;
                    matchedFields.push({ name: fieldName, text: text, html: displayHtml });
                    return;
                }
                
                // Check permissive (diacritic-stripped) match
                // We must strip parentheses content for Samam swara ignoring
                const stripAll = (t) => t.replace(/\([^)]*\)/g, '').replace(/[\u093E-\u094D\u0951-\u0957\u1CD0-\u1CFF\u0964\u0965\u0966-\u096F0-9]/g, '');
                const textPermissive = stripAll(textNoSpaces);
                const qPermissive = stripAll(qNoSpaces);
                if (textPermissive.toLowerCase().includes(qPermissive)) {
                    score += fieldScore * 0.8;
                    matchedFields.push({ name: fieldName, text: text, html: displayHtml, matchedInDevanagari: true });
                    return;
                }
                
                // Check Latin match if input is Latin
                if (isLatin) {
                    const qLatin = normalizeLatin(qNoSpaces);
                    // Match against various latin fields found in entries
                    if (fieldName === 'Mantra' && entry.mantra_latin && entry.mantra_latin.includes(qLatin)) {
                        score += fieldScore * 0.75;
                        matchedFields.push({ name: fieldName, text: text, html: displayHtml });
                    } else if (fieldName === 'Rik' && entry.rik_latin && entry.rik_latin.includes(qLatin)) {
                        score += fieldScore * 0.75;
                        matchedFields.push({ name: fieldName, text: text, html: displayHtml });
                    } else if (fieldName === 'Title' && entry.title_latin && entry.title_latin.includes(qLatin)) {
                        score += fieldScore * 0.75;
                        matchedFields.push({ name: fieldName, text: text, html: displayHtml });
                    } else if (devanagariQuery) {
                        // Fallback: check Devanagari conversion match
                        const textLatin = textNoSpaces.replace(/[\u093E-\u094D\u0951-\u0954]/g, '');
                        const dqNoSpaces = devanagariQuery.replace(wsRegex, '');
                        if (textLatin.toLowerCase().includes(dqNoSpaces.toLowerCase())) {
                            score += fieldScore * 0.65;
                            matchedFields.push({ name: fieldName, text: text, html: displayHtml });
                        }
                    }
                }
            };
            
            checkField(entry.mantra_clean, 10, 'Mantra', entry.mantra_html);
            checkField(entry.rik_clean, 8, 'Rik', entry.rik_html);
            
            for (const c of entry.classifications) {
                checkField(c.rishi_clean, 7, 'Rishi', c.rishi);
                // Latin match for Rishi
                if (isLatin && c.rishi_latin && c.rishi_latin.includes(normalizeLatin(q))) {
                    score += 5; matchedFields.push({ name: 'Rishi', text: c.rishi_clean, html: c.rishi });
                }
                
                checkField(c.devata_clean, 6, 'Devata', c.devata);
                // Latin match for Devata
                if (isLatin && c.devata_latin && c.devata_latin.includes(normalizeLatin(q))) {
                    score += 4; matchedFields.push({ name: 'Devata', text: c.devata_clean, html: c.devata });
                }
                
                checkField(c.chandas_clean, 4, 'Chandas', c.chandas);
            }
            
            checkField(entry.title_clean, 5, 'Title', entry.title_html);
            checkField(entry.metadata_clean, 3, 'Metadata', entry.metadata_html);
            
            if (score > 0) {
                results.push({ ...entry, score, matchedFields });
            }
        }
        results.sort((a, b) => b.score - a.score);
        return results.slice(0, 50);
    };
    
    if (searchInput) {
        let debounceTimer;
        searchInput.addEventListener('input', function() {
            clearTimeout(debounceTimer);
            debounceTimer = setTimeout(() => {
                const query = this.value.trim();
                if (!query) {
                    if (searchResults) searchResults.innerHTML = '';
                    return;
                }
                if (!searchIndex) {
                    if (searchResults) searchResults.innerHTML = '<div class="search-loading">Loading search index...</div>';
                    return;
                }
                const q = query.toLowerCase().trim();
                const isLatin = /[a-z]/.test(q) && !/[\u0900-\u097F]/.test(q);
                const devanagariQuery = isLatin ? latinToDevanagari(q) : null;
                const results = performSearch(query, isLatin, devanagariQuery);
                if (results.length === 0) {
                    searchResults.innerHTML = '<div class="search-no-results"><div class="icon">🔍</div>No results found for "' + query + '"</div>';
                    return;
                }
                let html = '';
                for (const r of results) {
                    const classInfo = r.classifications.length > 0 
                        ? r.classifications.map(c => [c.rishi, c.devata, c.chandas].filter(Boolean).join(' | ')).filter(Boolean).join('; ')
                        : '';
                    const fieldLabels = { 'Mantra': 'मन्त्र', 'Rik': 'ऋक्', 'Rishi': 'ऋषि', 'Devata': 'देवता', 'Chandas': 'छन्दस्', 'Title': 'शीर्षक', 'Metadata': 'विवरण' };
                    let fieldsHtml = '';
                    for (const mf of r.matchedFields) {
                        const highlighted = highlightText(mf.html || mf.text, query, devanagariQuery);
                        const label = fieldLabels[mf.name] || mf.name;
                        fieldsHtml += `<div class="search-result-field"><span class="search-result-field-label">${label}</span><div class="search-result-text">${highlighted}</div></div>`;
                    }
                    html += `<div class="search-result-item">
                        <div class="search-result-ref"><a href="${depthPrefix}${r.link}">${r.ref} — ${r.parva_title}, Kandah ${r.kandah_num}</a></div>
                        <div class="search-result-meta">${classInfo || ''}</div>
                        ${fieldsHtml}
                    </div>`;
                }
                searchResults.innerHTML = html;
                
                // Add click handlers to result items for navigation
                document.querySelectorAll('.search-result-item').forEach(item => {
                    let startX, startY;
                    item.addEventListener('mousedown', function(e) {
                        if (e.button !== 0) return;
                        startX = e.clientX;
                        startY = e.clientY;
                    });
                    item.addEventListener('mouseup', function(e) {
                        if (e.button !== 0) return;
                        const dx = Math.abs(e.clientX - startX);
                        const dy = Math.abs(e.clientY - startY);
                        if (dx > 5 || dy > 5) return;
                        const selection = window.getSelection();
                        if (selection && selection.toString().trim().length > 0) {
                            return;
                        }
                        const link = this.querySelector('.search-result-ref a');
                        if (link) {
                            // Extract reference from text (e.g. "1.1.1 — ...")
                            const refPart = link.textContent.split('—')[0].trim();
                            if (refPart && window.resolveJump) {
                                e.preventDefault();
                                window.resolveJump(refPart, true);
                                closeSearchModal();
                            } else {
                                window.location.href = link.href;
                            }
                        }
                    });
                    // Double-click always navigates
                    item.addEventListener('dblclick', function(e) {
                        const link = this.querySelector('.search-result-ref a');
                        if (link) {
                            window.location.href = link.href;
                        }
                    });
                });
            }, 250);
        });
    }
    
    // Audio error handling
    document.querySelectorAll('audio').forEach(audio => {
        audio.addEventListener('error', function() {
            const container = this.closest('.audio-section');
            if (container) {
                container.innerHTML = `
                    <div class="audio-pending">
                        <span>🎵</span>
                        <span>Audio coming soon</span>
                    </div>
                `;
            }
        });
    });

    // In-place Sayana Bhashyam Commentary Pane + Global Gloss Language (EN / HI)
    const GLOSS_LANG_KEY = 'jsv_gloss_lang';
    let currentGlossLang = 'en';
    try {
        const savedLang = localStorage.getItem(GLOSS_LANG_KEY);
        if (savedLang === 'en' || savedLang === 'hi') currentGlossLang = savedLang;
    } catch (e) {}

    const syncGlossLangButtons = () => {
        document.querySelectorAll('.gloss-lang-btn').forEach(btn => {
            const isActive = btn.getAttribute('data-gloss-lang') === currentGlossLang;
            btn.classList.toggle('active', isActive);
            btn.setAttribute('aria-pressed', isActive ? 'true' : 'false');
        });
    };

    const renderBhashyamPane = (pane, ksvNum, entry, paneLang = null) => {
        const activeGlossLang = (paneLang === 'en' || paneLang === 'hi')
            ? paneLang
            : (pane.getAttribute('data-gloss-lang') || currentGlossLang);
        pane.setAttribute('data-gloss-lang', activeGlossLang);
        pane.innerHTML = '';

        const header = document.createElement('div');
        header.className = 'bhashyam-pane-header';

        const titleWrap = document.createElement('div');
        titleWrap.className = 'bhashyam-pane-title';

        const titleSpan = document.createElement('span');
        titleSpan.className = 'sanskrit-text bhashyam-title-sa';
        titleSpan.textContent = 'सायणभाष्यम्';
        titleWrap.appendChild(titleSpan);

        const metaSpan = document.createElement('span');
        metaSpan.className = 'bhashyam-title-meta';
        const refParts = [];
        if (entry.ksv_num) refParts.push(`KSV #${entry.ksv_num}`);
        else if (String(ksvNum).startsWith('JSV-')) refParts.push('JSV');
        if (entry.ksv_ref) refParts.push(entry.ksv_ref);
        if (entry.rv_ref) refParts.push(`RV ${entry.rv_ref}`);
        metaSpan.textContent = refParts.length ? `• ${refParts.join(' · ')}` : '';
        titleWrap.appendChild(metaSpan);

        const closeBtn = document.createElement('button');
        closeBtn.type = 'button';
        closeBtn.className = 'bhashyam-close-btn';
        closeBtn.setAttribute('aria-label', 'Close commentary pane');
        closeBtn.textContent = '✕';
        closeBtn.addEventListener('click', () => {
            pane.hidden = true;
            pane.removeAttribute('data-active-ksv');
            const entryBox = pane.closest('.sama-entry');
            if (entryBox) {
                entryBox.querySelectorAll('.bhashyam-toggle-btn').forEach(b => b.setAttribute('aria-expanded', 'false'));
            }
        });

        header.appendChild(titleWrap);
        header.appendChild(closeBtn);
        pane.appendChild(header);

        // 1. Translations & AI-Assisted Gloss Section (Wilson / Literal EN or HI / Griffith)
        const enItems = [];
        if (entry.wilson_meaning) {
            enItems.push({
                label: 'H.H. Wilson (after Sāyaṇa)',
                text: entry.wilson_meaning,
                badge: 'Traditional',
                isDeva: false
            });
        }
        if (entry.literal_meaning || entry.literal_meaning_hi) {
            const useHindi = activeGlossLang === 'hi' && entry.literal_meaning_hi;
            enItems.push({
                label: useHindi ? 'भावार्थः (सायणभाष्य-पदपाठाधारितः)' : 'Literal English (Sāyaṇa & Padapāṭha)',
                text: useHindi ? entry.literal_meaning_hi : (entry.literal_meaning || entry.literal_meaning_hi),
                badge: useHindi ? 'AI-Assisted Gloss · हिन्दी' : 'AI-Assisted Gloss · EN',
                isDeva: Boolean(useHindi),
                isAiGloss: Boolean(entry.literal_meaning && entry.literal_meaning_hi)
            });
        }
        if (entry.english_meaning) {
            enItems.push({
                label: entry.english_source || 'Ralph T. H. Griffith',
                text: entry.english_meaning,
                badge: 'Poetic',
                isDeva: false
            });
        }

        if (enItems.length > 0) {
            const enSec = document.createElement('div');
            enSec.className = 'bhashyam-section bhashyam-section-en';

            const enLbl = document.createElement('div');
            enLbl.className = 'bhashyam-section-label';
            enLbl.textContent = enItems.length > 1 ? 'Translations & Literal Meaning' : 'English Meaning';
            enSec.appendChild(enLbl);

            enItems.forEach(item => {
                const card = document.createElement('div');
                card.className = 'bhashyam-translation-item';

                const metaRow = document.createElement('div');
                metaRow.className = 'bhashyam-translation-meta';

                const nameSpan = document.createElement('span');
                nameSpan.className = item.isDeva ? 'bhashyam-translation-name sanskrit-text' : 'bhashyam-translation-name';
                nameSpan.textContent = item.label;
                metaRow.appendChild(nameSpan);

                if (item.isAiGloss) {
                    const pill = document.createElement('div');
                    pill.className = 'bhashyam-gloss-pill';
                    pill.setAttribute('role', 'group');
                    pill.setAttribute('aria-label', 'Switch AI gloss language');

                    const tag = document.createElement('span');
                    tag.className = 'bhashyam-gloss-tag';
                    tag.textContent = 'AI-Assisted Gloss';
                    pill.appendChild(tag);

                    [['en', 'EN'], ['hi', 'हिन्दी']].forEach(([code, lbl]) => {
                        const b = document.createElement('button');
                        b.type = 'button';
                        const isActive = (activeGlossLang === 'hi' && code === 'hi') || (activeGlossLang !== 'hi' && code === 'en');
                        b.className = isActive ? 'bhashyam-gloss-lang-btn active' : 'bhashyam-gloss-lang-btn';
                        b.setAttribute('aria-pressed', isActive ? 'true' : 'false');
                        b.textContent = lbl;
                        b.addEventListener('click', (ev) => {
                            ev.stopPropagation();
                            renderBhashyamPane(pane, ksvNum, entry, code);
                        });
                        pill.appendChild(b);
                    });

                    metaRow.appendChild(pill);
                } else if (enItems.length > 1 && item.badge) {
                    const badge = document.createElement('span');
                    badge.className = 'bhashyam-translation-badge';
                    badge.textContent = item.badge;
                    metaRow.appendChild(badge);
                }

                card.appendChild(metaRow);

                const enText = document.createElement('p');
                enText.className = item.isDeva ? 'bhashyam-hindi-text sanskrit-text' : 'bhashyam-english-text';
                enText.textContent = item.text;
                card.appendChild(enText);

                enSec.appendChild(card);
            });
            pane.appendChild(enSec);
        }

        // 2. Sanskrit Original (Sayana Bhashyam) Section
        if (!entry.sanskrit_bhashya && !entry.ksv_num && !entry.rv_ref) {
            const flagBox = document.createElement('div');
            flagBox.className = 'bhashyam-flag-box';

            const flagTitle = document.createElement('div');
            flagTitle.className = 'bhashyam-flag-title';
            flagTitle.textContent = '⚠ Flagged: No Corresponding KSV Ṛk';
            flagBox.appendChild(flagTitle);

            const flagDesc = document.createElement('div');
            flagDesc.className = 'bhashyam-flag-desc';
            const noteSuffix = entry.note ? ` (${entry.note})` : '';
            flagDesc.textContent = `This Jaiminīya Saṃhitā/Āraṇyakam Ṛk has no corresponding mantra in the Kauthuma Saṃhitā (KSV) reconciliation table${noteSuffix}, so Sāyaṇa Bhāṣyam text is not available.`;
            flagBox.appendChild(flagDesc);

            pane.appendChild(flagBox);
        } else if (entry.sanskrit_bhashya || entry.ksv_padapatha || entry.wikisource_url) {
            const saSec = document.createElement('div');
            saSec.className = 'bhashyam-section bhashyam-section-sa';

            const saLbl = document.createElement('div');
            saLbl.className = 'bhashyam-section-label';
            saLbl.textContent = entry.sanskrit_bhashya
                ? 'सायणभाष्यम् (Sanskrit Original)'
                : 'कौथुम-पदपाठः (KSV Padapāṭha)';
            if (entry.sanskrit_bhashya && entry.needs_proofreading) {
                const ocrBadge = document.createElement('span');
                ocrBadge.className = 'bhashyam-ocr-badge';
                ocrBadge.textContent = 'OCR Draft · Needs Proofreading';
                saLbl.appendChild(ocrBadge);
            }
            saSec.appendChild(saLbl);

            if (entry.sanskrit_bhashya) {
                const saWrap = document.createElement('div');
                saWrap.className = 'bhashyam-sanskrit-wrap';
                const isLong = entry.sanskrit_bhashya.length > 480;
                if (isLong) saWrap.classList.add('is-collapsed');

                entry.sanskrit_bhashya.split(/\n\n+/).forEach(para => {
                    const p = document.createElement('p');
                    p.className = 'bhashyam-sanskrit-text sanskrit-text';
                    p.textContent = para;
                    saWrap.appendChild(p);
                });
                saSec.appendChild(saWrap);

                if (isLong) {
                    const moreBtn = document.createElement('button');
                    moreBtn.type = 'button';
                    moreBtn.className = 'bhashyam-expand-btn';
                    moreBtn.textContent = 'Show full Bhāṣyam ▾';
                    moreBtn.addEventListener('click', () => {
                        const collapsed = saWrap.classList.toggle('is-collapsed');
                        moreBtn.textContent = collapsed ? 'Show full Bhāṣyam ▾' : 'Collapse Bhāṣyam ▴';
                    });
                    saSec.appendChild(moreBtn);
                }
                if (entry.sanskrit_source_note) {
                    const srcNote = document.createElement('div');
                    srcNote.className = 'bhashyam-source-note';
                    srcNote.textContent = entry.sanskrit_source_note;
                    saSec.appendChild(srcNote);
                }
            } else {
                if (entry.ksv_padapatha) {
                    const p = document.createElement('p');
                    p.className = 'bhashyam-sanskrit-text sanskrit-text';
                    p.textContent = entry.ksv_padapatha;
                    saSec.appendChild(p);
                }
                const note = document.createElement('div');
                note.className = 'bhashyam-source-note';
                note.textContent = 'KSV mantra present, but Sanskrit Sāyaṇa Bhāṣyam text is not yet sourced in this edition; see the Kauthuma Saṃhitā edition below.';
                saSec.appendChild(note);
            }
            pane.appendChild(saSec);
        }

        // Footer with external reference links
        const footer = document.createElement('div');
        footer.className = 'bhashyam-pane-footer';

        if (entry.rv_ref) {
            const parts = entry.rv_ref.split('.');
            if (parts.length === 3) {
                const rvLink = document.createElement('a');
                rvLink.href = `https://hvram1.github.io/rigveda.sanatana.in/rik/${parts[0]}/${parts[1]}/${parts[2]}/`;
                rvLink.target = '_blank';
                rvLink.rel = 'noopener noreferrer';
                rvLink.className = 'bhashyam-ext-link';
                rvLink.textContent = `Rigveda ${entry.rv_ref} ↗`;
                footer.appendChild(rvLink);
            }
        }
        if (entry.wikisource_url) {
            const wsLink = document.createElement('a');
            wsLink.href = entry.wikisource_url;
            wsLink.target = '_blank';
            wsLink.rel = 'noopener noreferrer';
            wsLink.className = 'bhashyam-ext-link';
            wsLink.textContent = 'Sāmaveda Sāyaṇa Bhāṣya (Wikisource) ↗';
            footer.appendChild(wsLink);
        }
        if (footer.childNodes.length > 0) {
            pane.appendChild(footer);
        }
    };

    document.querySelectorAll('.bhashyam-toggle-btn').forEach(btn => {
        btn.addEventListener('click', function() {
            const ksvNum = this.getAttribute('data-ksv-num');
            const samaEntry = this.closest('.sama-entry');
            if (!samaEntry || !ksvNum) return;
            const pane = samaEntry.querySelector('.bhashyam-pane');
            if (!pane) return;

            const isSameOpen = !pane.hidden && pane.getAttribute('data-active-ksv') === ksvNum;
            samaEntry.querySelectorAll('.bhashyam-toggle-btn').forEach(b => b.setAttribute('aria-expanded', 'false'));

            if (isSameOpen) {
                pane.hidden = true;
                pane.removeAttribute('data-active-ksv');
                return;
            }

            // Open or switch to this KSV's commentary
            pane.removeAttribute('data-gloss-lang');
            const data = window.JSV_SAYANA_BHASHYAM || {};
            const entry = data[ksvNum];
            if (!entry) return;

            renderBhashyamPane(pane, ksvNum, entry);
            pane.setAttribute('data-active-ksv', ksvNum);
            pane.hidden = false;
            this.setAttribute('aria-expanded', 'true');
        });
    });

    syncGlossLangButtons();
    document.querySelectorAll('.gloss-lang-btn').forEach(btn => {
        btn.addEventListener('click', function() {
            const lang = this.getAttribute('data-gloss-lang');
            if (lang !== 'en' && lang !== 'hi') return;
            currentGlossLang = lang;
            try {
                localStorage.setItem(GLOSS_LANG_KEY, lang);
            } catch (e) {}
            syncGlossLangButtons();

            // Re-render any currently open Bhashyam panes live
            const data = window.JSV_SAYANA_BHASHYAM || {};
            document.querySelectorAll('.bhashyam-pane:not([hidden])').forEach(pane => {
                const activeKsv = pane.getAttribute('data-active-ksv');
                if (activeKsv && data[activeKsv]) {
                    renderBhashyamPane(pane, activeKsv, data[activeKsv], lang);
                }
            });
        });
    });
});
