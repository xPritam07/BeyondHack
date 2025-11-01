(function () {
  const composer = document.getElementById('composer');
  const input = document.getElementById('textInput');
  const messages = document.getElementById('messages');
  const themeToggle = document.getElementById('themeToggle');

  const languageSelect = document.getElementById('languageSelect');
  const clearBtn = document.getElementById('clearBtn');

  const USER_AVATAR = '/static/images/bot_male.svg';
  const BOT_AVATAR = '/static/images/bot_female.svg';

  let synthesis = window.speechSynthesis;
  let audioEnabled = false;
  let selectedLanguageCode = 'en';
  let isSending = false;

  // Theme management
  try {
    const savedTheme = localStorage.getItem('theme') || 'light';
    document.body.setAttribute('data-theme', savedTheme);
  } catch (error) {
    console.error('Error loading theme:', error);
    document.body.setAttribute('data-theme', 'light');
  }

  if (themeToggle) {
    themeToggle.addEventListener('click', () => {
      try {
        const currentTheme = document.body.getAttribute('data-theme');
        const newTheme = currentTheme === 'light' ? 'dark' : 'light';
        document.body.setAttribute('data-theme', newTheme);
        localStorage.setItem('theme', newTheme);
        themeToggle.setAttribute('aria-label', `Switch to ${currentTheme} mode`);
        showToast(`${newTheme.charAt(0).toUpperCase() + newTheme.slice(1)} mode activated`, 'success');
      } catch (error) {
        console.error('Error switching theme:', error);
        showToast('Failed to switch theme', 'error');
      }
    });
  }



  // Language selection
  if (languageSelect) {
    // Set initial language code
    const initialOption = languageSelect.options[languageSelect.selectedIndex];
    selectedLanguageCode = initialOption.getAttribute('data-code');
    
    languageSelect.addEventListener('change', (e) => {
      const selectedOption = e.target.options[e.target.selectedIndex];
      selectedLanguageCode = selectedOption.getAttribute('data-code');
      console.log('Language changed to:', e.target.value, 'Code:', selectedLanguageCode);
      showToast(`Language changed to ${e.target.value}`, 'success');
    });
  }

  // Clear chat
  if (clearBtn) {
    clearBtn.addEventListener('click', () => {
      if (confirm('Are you sure you want to clear the chat history? This action cannot be undone.')) {
        try {
          messages.innerHTML = '';
          showToast('Chat history cleared', 'success');
          
          const announcement = document.createElement('div');
          announcement.setAttribute('role', 'status');
          announcement.setAttribute('aria-live', 'polite');
          announcement.className = 'sr-only';
          announcement.textContent = 'Chat history has been cleared';
          document.body.appendChild(announcement);
          setTimeout(() => announcement.remove(), 1000);
        } catch (error) {
          console.error('Error clearing chat:', error);
          showToast('Failed to clear chat history', 'error');
        }
      }
    });
  }





  function two(n) { return (n < 10 ? '0' + n : '' + n); }
  
  function nowTimeStr() {
    const d = new Date();
    return two(d.getHours()) + ':' + two(d.getMinutes());
  }

  function scrollToBottom() {
    try {
      messages.scrollTop = messages.scrollHeight;
    } catch (error) {
      console.error('Scroll error:', error);
    }
  }

  function renderMarkdown(text) {
    if (!text && text !== 0) return '';
    return String(text)
      .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
      .replace(/\*(.*?)\*/g, '<em>$1</em>')
      .replace(/`(.*?)`/g, '<code>$1</code>')
      .replace(/^### (.*$)/gm, '<h3>$1</h3>')
      .replace(/^## (.*$)/gm, '<h2>$1</h2>')
      .replace(/^# (.*$)/gm, '<h1>$1</h1>')
      .replace(/^- (.*$)/gm, '<li>$1</li>')
      .replace(/(<li>.*<\/li>)/s, '<ul>$1</ul>')
      .replace(/\n/g, '<br>');
  }

  let currentAudio = null;
  let currentAudioButton = null;

  function speak(text, buttonElement) {
    console.log('Requesting backend audio for:', text.substring(0, 50));
    
    // If audio is playing, stop it
    if (currentAudio && !currentAudio.paused) {
      currentAudio.pause();
      currentAudio = null;
      if (currentAudioButton) {
        currentAudioButton.innerHTML = '🔊';
        currentAudioButton.classList.remove('playing');
      }
      currentAudioButton = null;
      return;
    }
    
    const cleanText = text.replace(/<br>/g, ' ').replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&amp;/g, '&').replace(/&quot;/g, '"').replace(/&#039;/g, "'");
    
    if (!cleanText.trim()) {
      showToast('No text to read', 'warning');
      return;
    }
    
    // Update button to loading state
    if (buttonElement) {
      buttonElement.innerHTML = '⏳';
      buttonElement.classList.add('loading');
    }
    
    const selectedLanguage = languageSelect ? languageSelect.value : 'English';
    const payload = new URLSearchParams();
    payload.append('text', cleanText);
    payload.append('language', selectedLanguage);
    
    fetch('/audio', {
      method: 'POST',
      headers: { 'Content-Type': 'application/x-www-form-urlencoded;charset=UTF-8' },
      body: payload.toString()
    })
    .then(response => {
      if (!response.ok) throw new Error('Audio failed');
      return response.blob();
    })
    .then(audioBlob => {
      const audioUrl = URL.createObjectURL(audioBlob);
      currentAudio = new Audio(audioUrl);
      currentAudioButton = buttonElement;
      
      currentAudio.onplay = () => {
        if (buttonElement) {
          buttonElement.innerHTML = '⏸️';
          buttonElement.classList.remove('loading');
          buttonElement.classList.add('playing');
        }
      };
      
      currentAudio.onended = () => {
        URL.revokeObjectURL(audioUrl);
        currentAudio = null;
        if (buttonElement) {
          buttonElement.innerHTML = '🔊';
          buttonElement.classList.remove('playing');
        }
        currentAudioButton = null;
      };
      
      currentAudio.onpause = () => {
        if (buttonElement) {
          buttonElement.innerHTML = '🔊';
          buttonElement.classList.remove('playing');
        }
      };
      
      currentAudio.play();
    })
    .catch(error => {
      console.error('Audio error:', error);
      showToast('Audio failed', 'error');
      if (buttonElement) {
        buttonElement.innerHTML = '🔊';
        buttonElement.classList.remove('loading');
      }
    });
  }

  function copyToClipboard(text) {
    const cleanText = text.replace(/<br>/g, '\n').replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&amp;/g, '&').replace(/&quot;/g, '"').replace(/&#039;/g, "'");
    
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(cleanText)
        .then(() => {
          showToast('Message copied!', 'success');
        })
        .catch(err => {
          console.error('Clipboard error:', err);
          fallbackCopy(cleanText);
        });
    } else {
      fallbackCopy(cleanText);
    }
  }

  function fallbackCopy(text) {
    try {
      const textarea = document.createElement('textarea');
      textarea.value = text;
      textarea.style.position = 'fixed';
      textarea.style.opacity = '0';
      document.body.appendChild(textarea);
      textarea.select();
      const success = document.execCommand('copy');
      document.body.removeChild(textarea);
      
      if (success) {
        showToast('Message copied!', 'success');
      } else {
        showToast('Failed to copy message', 'error');
      }
    } catch (error) {
      console.error('Fallback copy error:', error);
      showToast('Copy not supported in this browser', 'error');
    }
  }



  function showToast(message, type = 'info') {
    const toast = document.createElement('div');
    toast.className = 'toast toast-' + type;
    toast.setAttribute('role', 'alert');
    toast.setAttribute('aria-live', 'polite');
    
    const icon = type === 'success' ? '✓' : type === 'error' ? '✕' : type === 'warning' ? '⚠' : 'ℹ';
    toast.innerHTML = `<span class="toast-icon">${icon}</span><span class="toast-message">${renderMarkdown(message)}</span>`;
    
    document.body.appendChild(toast);
    setTimeout(() => toast.classList.add('show'), 10);
    setTimeout(() => {
      toast.classList.remove('show');
      setTimeout(() => toast.remove(), 300);
    }, 3000);
  }

  function appendMessage(text, who, isTyping = false, save = true, links = null) {
    const row = document.createElement('div');
    row.className = 'row ' + (who === 'user' ? 'user' : 'bot') + ' fade-in';
    row.setAttribute('role', 'article');
    row.setAttribute('aria-label', `${who === 'user' ? 'Your' : 'Bot'} message`);

    const imgWrap = document.createElement('div');
    imgWrap.className = 'img-msg';
    imgWrap.setAttribute('aria-hidden', 'true');
    const img = document.createElement('img');
    img.src = who === 'user' ? USER_AVATAR : BOT_AVATAR;
    img.alt = who === 'user' ? 'Your avatar' : 'Bot avatar';
    imgWrap.appendChild(img);

    const bubble = document.createElement('div');
    bubble.className = 'bubble ' + (who === 'user' ? 'user' : 'bot');
    
    if (isTyping) {
      bubble.innerHTML = '<div class="typing-indicator" aria-label="Bot is typing"><span></span><span></span><span></span></div>';
    } else {
      const messageContent = document.createElement('div');
      messageContent.className = 'message-content';
      messageContent.innerHTML = renderMarkdown(text);
      bubble.appendChild(messageContent);
      
      const actions = document.createElement('div');
      actions.className = 'message-actions';
      
      const copyBtn = document.createElement('button');
      copyBtn.className = 'action-btn';
      copyBtn.innerHTML = '📋';
      copyBtn.setAttribute('aria-label', 'Copy message');
      copyBtn.setAttribute('title', 'Copy message');
      copyBtn.onclick = (e) => {
        e.preventDefault();
        copyToClipboard(text);
      };
      
      const speakBtn = document.createElement('button');
      speakBtn.className = 'action-btn';
      speakBtn.innerHTML = '🔊';
      speakBtn.setAttribute('aria-label', 'Read message aloud');
      speakBtn.setAttribute('title', 'Read aloud');
      speakBtn.setAttribute('data-text', text);
      speakBtn.onclick = (e) => {
        e.preventDefault();
        const messageText = e.target.getAttribute('data-text');
        speak(messageText, e.target);
      };
      
      const time = document.createElement('div');
      time.className = 'time';
      time.textContent = nowTimeStr();
      time.setAttribute('aria-label', `Sent at ${nowTimeStr()}`);
      
      actions.appendChild(copyBtn);
      actions.appendChild(speakBtn);
      actions.appendChild(time);
      bubble.appendChild(actions);
      
      // Add related links if provided
      if (links && links.length > 0) {
        const linksContainer = document.createElement('div');
        linksContainer.className = 'related-links';
        linksContainer.innerHTML = '<h4>Related Links:</h4>';
        
        links.forEach(link => {
          if (link.url && link.title) {
            const linkElement = document.createElement('a');
            linkElement.href = link.url;
            linkElement.target = '_blank';
            linkElement.rel = 'noopener noreferrer';
            linkElement.textContent = link.title;
            linkElement.className = 'related-link';
            linksContainer.appendChild(linkElement);
          }
        });
        
        bubble.appendChild(linksContainer);
      }


    }

    row.appendChild(imgWrap);
    row.appendChild(bubble);
    messages.appendChild(row);
    scrollToBottom();
    
    return row;
  }

  function sendMessage(text) {
    if (isSending) {
      showToast('Please wait for the current message to complete', 'warning');
      return;
    }

    isSending = true;
    
    // Add loading animation to send button
    const sendBtn = document.getElementById('sendBtn');
    sendBtn.classList.add('loading');
    sendBtn.disabled = true;
    
    // Add loading state to input
    input.classList.add('loading');
    input.disabled = true;
    
    const typingRow = appendMessage('', 'bot', true);
    window.currentTypingRow = typingRow;
    const payload = new URLSearchParams();
    payload.append('msg', text);
    
    // Get selected language
    const selectedLanguage = languageSelect ? languageSelect.value : 'English';
    console.log('Sending language:', selectedLanguage);
    payload.append('language', selectedLanguage);

    const timeout = setTimeout(() => {
      if (window.currentTypingRow) {
        window.currentTypingRow.remove();
        window.currentTypingRow = null;
      }
      appendMessage("⚠️ Request timeout. Please try again.", 'bot');
      
      // Remove loading animations
      sendBtn.classList.remove('loading');
      sendBtn.disabled = false;
      input.classList.remove('loading');
      input.disabled = false;
      isSending = false;
      showToast('Request timed out', 'error');
    }, 180000);

    fetch('/get', {
      method: 'POST',
      headers: { 'Content-Type': 'application/x-www-form-urlencoded;charset=UTF-8' },
      body: payload.toString()
    })
      .then(async resp => {
        clearTimeout(timeout);
        if (!resp.ok) {
          const errText = await resp.text().catch(() => resp.statusText);
          throw new Error(errText || `Server error: ${resp.status}`);
        }
        return resp.text();
      })
      .then(data => {
        if (window.currentTypingRow) {
          window.currentTypingRow.remove();
          window.currentTypingRow = null;
        }
        
        if (data && data.trim()) {
          console.log('Received data:', data.substring(0, 100));
          try {
            // Try to parse as JSON (response with links)
            const responseData = JSON.parse(data);
            console.log('Parsed response data:', responseData);
            if (responseData.text) {
              console.log('Links found:', responseData.links);
              appendMessage(responseData.text, 'bot', false, true, responseData.links);
            } else {
              appendMessage(data, 'bot');
            }
          } catch (e) {
            console.log('Failed to parse JSON, treating as plain text:', e);
            // Plain text response
            appendMessage(data, 'bot');
          }
        } else {
          appendMessage("I received your message but couldn't generate a response. Please try again.", 'bot');
        }
        
        // Remove loading animations
        sendBtn.classList.remove('loading');
        sendBtn.disabled = false;
        input.classList.remove('loading');
        input.disabled = false;
        isSending = false;
      })
      .catch(err => {
        clearTimeout(timeout);
        if (window.currentTypingRow) {
          window.currentTypingRow.remove();
          window.currentTypingRow = null;
        }
        const errorMessage = err.message || 'Unknown error occurred';
        appendMessage("⚠️ Error: " + errorMessage, 'bot');
        console.error("Chat request failed:", err);
        showToast('Failed to send message', 'error');
        
        // Remove loading animations
        sendBtn.classList.remove('loading');
        sendBtn.disabled = false;
        input.classList.remove('loading');
        input.disabled = false;
        isSending = false;
      });
  }

  composer.addEventListener('submit', function (ev) {
    ev.preventDefault();
    const text = input.value.trim();
    
    if (!text) {
      showToast('Please enter a message', 'warning');
      return;
    }

    if (text.length > 5000) {
      showToast('Message too long. Maximum 5000 characters.', 'error');
      return;
    }

    // Hide welcome screen on first message
    const mainSpace = document.querySelector('.mainSpace');
    if (mainSpace) {
      mainSpace.classList.add('displayNone');
    }

    appendMessage(text, 'user');
    input.value = '';
    input.focus();
    sendMessage(text);
  });

  input.addEventListener('keydown', function (e) {
    if (e.key === 'Escape') {
      input.value = '';
      input.blur();
    }
  });



  document.addEventListener('visibilitychange', () => {
    if (document.hidden && synthesis) {
      synthesis.cancel();
    }
  });

  window.addEventListener('beforeunload', () => {
    if (synthesis) synthesis.cancel();
  });

})();