document.addEventListener('DOMContentLoaded', function() {
    const chatMessages = document.getElementById('chat-messages');
    const userInput = document.getElementById('user-input');
    const sendButton = document.getElementById('send-btn');
    const viewHistoryBtn = document.getElementById('view-history-btn');
    const suggestedResponses = document.getElementById('suggested-responses');
    const languageSelect = document.getElementById('language-select');
    
    // Set default language
    let currentLanguage = 'en';

    // Get current time in format HH:MM am/pm
    function getCurrentTime() {
        const now = new Date();
        let hours = now.getHours();
        const minutes = now.getMinutes().toString().padStart(2, '0');
        const ampm = hours >= 12 ? 'pm' : 'am';
        hours = hours % 12;
        hours = hours ? hours : 12; // the hour '0' should be '12'
        return `${hours}:${minutes} ${ampm}`;
    }
    
    // Update UI text based on selected language
    function updateUILanguage(lang) {
        currentLanguage = lang;
        
        // Update page title
        document.getElementById('page-title').textContent = translations[lang].title;
        
        // Update header
        document.getElementById('header-title').textContent = translations[lang].header;
        document.getElementById('header-subtitle').textContent = translations[lang].subheader;
        
        // Update date indicator
        document.getElementById('today-text').textContent = translations[lang].today;
        
        // Update disclaimer
        document.getElementById('disclaimer-text').textContent = translations[lang].disclaimer;
        document.getElementById('learn-more-text').textContent = translations[lang].learn_more;
        
        // Update greeting if it's the first message
        const firstMessage = document.querySelector('.chat-messages .bot-message:first-child p');
        if (firstMessage && firstMessage.id === 'greeting-text') {
            firstMessage.textContent = translations[lang].greeting;
        }
        
        // Update suggested responses
        document.getElementById('suggestion-1').textContent = translations[lang].suggestion1;
        document.getElementById('suggestion-2').textContent = translations[lang].suggestion2;
        document.getElementById('suggestion-3').textContent = translations[lang].suggestion3;
        
        // Update input placeholder
        userInput.placeholder = translations[lang].message_placeholder;
        
        // Update data-value attributes for suggested responses
        document.querySelectorAll('.suggested-response').forEach((item, index) => {
            const keys = ['suggestion1', 'suggestion2', 'suggestion3'];
            item.setAttribute('data-value', translations[lang][keys[index]]);
        });
    }

    // Add message to chat
    function addMessage(message, isUser) {
        const messageDiv = document.createElement('div');
        messageDiv.classList.add('message', isUser ? 'user-message' : 'bot-message');

        const messagePara = document.createElement('p');
        messagePara.textContent = message;
        
        const timeSpan = document.createElement('span');
        timeSpan.classList.add('message-time');
        timeSpan.textContent = getCurrentTime();

        messageDiv.appendChild(messagePara);
        messageDiv.appendChild(timeSpan);
        chatMessages.appendChild(messageDiv);

        chatMessages.scrollTop = chatMessages.scrollHeight;
    }

    // Send message to Flask backend
    async function sendMessage(message) {
        const messageToSend = message || userInput.value.trim();
        if (messageToSend === '') return;

        addMessage(messageToSend, true);
        userInput.value = '';

        try {
            const response = await fetch('/chat', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ message: messageToSend })
            });

            const data = await response.json();
            addMessage(data.reply, false);
        } catch (error) {
            addMessage("⚠️ Error connecting to server.", false);
            console.error(error);
        }
    }

    // Handle suggested response clicks
    document.querySelectorAll('.suggested-response').forEach(item => {
        item.addEventListener('click', function() {
            const responseText = this.getAttribute('data-value');
            sendMessage(responseText);
        });
    });

    // Event listeners
    sendButton.addEventListener('click', () => sendMessage());
    userInput.addEventListener('keypress', function(e) {
        if (e.key === 'Enter') sendMessage();
    });
    
    // View chat history
    viewHistoryBtn.addEventListener('click', function() {
        fetch('/chat-history')
            .then(response => response.json())
            .then(data => {
                // Create a downloadable JSON file
                const jsonData = JSON.stringify(data, null, 2);
                const blob = new Blob([jsonData], { type: 'application/json' });
                const url = URL.createObjectURL(blob);
                
                // Create download link
                const a = document.createElement('a');
                a.href = url;
                a.download = 'chat_history.json';
                document.body.appendChild(a);
                a.click();
                
                // Clean up
                setTimeout(() => {
                    document.body.removeChild(a);
                    URL.revokeObjectURL(url);
                }, 100);
            })
            .catch(error => console.error('Error fetching chat history:', error));
    });

    // Handle back button
    document.querySelector('.back-button').addEventListener('click', function() {
        alert('Back button clicked');
    });

    // Handle menu button
    document.querySelector('.menu-button').addEventListener('click', function() {
        alert('Menu button clicked');
    });

    // Handle emoji button
    document.querySelector('.emoji-btn').addEventListener('click', function() {
        alert('Emoji selector clicked');
    });
    
    // Handle language selection
    languageSelect.addEventListener('change', function() {
        const selectedLanguage = this.value;
        updateUILanguage(selectedLanguage);
        
        // Send language preference to backend
        fetch('/set_language', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ language: selectedLanguage })
        }).catch(error => {
            console.error('Error setting language preference:', error);
        });
    });
    
    // Initialize UI with default language
    updateUILanguage(currentLanguage);
});
