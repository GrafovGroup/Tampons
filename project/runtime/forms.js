// Local-only validation and explicit previews of the recovered response states.
// There is no network or storage code here. Never report a lead as delivered.
(() => {
  'use strict';
  const t = (en, fr) => document.documentElement.lang.startsWith('fr') ? fr : en;
  const preview = t('Offline preview. Nothing was sent.', 'Aperçu hors ligne. Aucun envoi.');
  const labels = {
    name: t('Please enter your name.', 'Veuillez entrer votre nom.'),
    email: t('Please enter your email.', 'Veuillez entrer votre courriel.'),
    message: t('Please enter a message.', 'Veuillez entrer un message.')
  };
  const states = {
    'hero-quick-quote': {
      heading: t('Received', 'Reçu'),
      title: t("Thanks. We'll be in touch shortly.", "Merci : nous vous écrivons sous peu."),
      detail: t('A service advisor replies within one business day with a suggested frequency and a price.',
                'Un conseiller de service vous répondra en un jour ouvrable avec une fréquence suggérée et un prix.'),
      error: t('Your request could not be sent. Please try again in a moment.',
               "Votre demande n'a pas pu être envoyée. Réessayez dans un instant.")
    },
    'full-quote': {
      heading: t('Request received', 'Demande reçue'),
      title: t("Thanks. You'll hear from us inside two business days.", 'Merci : nous revenons vers vous sous deux jours ouvrables.'),
      detail: t('A service coordinator reviews the washroom count and proposes a site-walk window if your address sits on an existing route.',
                'Un coordonnateur de service examinera le nombre de salles de bains et proposera une fenêtre de visite si votre site se trouve sur une tournée.'),
      error: t('Your request could not be sent. Please try again in a moment, nothing was lost, your entries are still here.',
               "Votre demande n'a pas pu être envoyée. Réessayez dans un instant : vos réponses sont toujours là.")
    },
    contact: {
      title: t("Thanks, that's sent.", "Merci, c'est envoyé."),
      detail: t('A coordinator replies within one business day.', 'Un coordonnateur répond en un jour ouvrable.'),
      error: t('Your message could not be sent. Please try again in a moment, nothing was lost.',
               "Votre message n'a pas pu être envoyé. Réessayez dans un instant : rien n'a été perdu.")
    }
  };

  function clearError(field) {
    document.getElementById('contact-' + field.name + '-error')?.remove();
    field.removeAttribute('aria-invalid');
    field.removeAttribute('aria-describedby');
  }

  function validateContact(form) {
    let first;
    for (const [name, message] of Object.entries(labels)) {
      const field = form.elements.namedItem(name);
      clearError(field);
      const value = field.value.trim();
      const badEmail = name === 'email' && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(value);
      if (value && !badEmail) continue;
      const error = document.createElement('span');
      error.id = 'contact-' + name + '-error';
      error.setAttribute('role', 'alert');
      error.style.cssText = 'display:block;margin-top:6px;font-size:13.5px;color:#B4483E';
      error.textContent = !value ? message : t('Please enter a valid email address.', 'Veuillez entrer un courriel valide.');
      field.setAttribute('aria-invalid', 'true');
      field.setAttribute('aria-describedby', error.id);
      field.after(error);
      if (!first) first = field;
    }
    first?.focus();
    return !first;
  }

  function simulate(form) {
    const kind = form.dataset.form;
    const copy = states[kind];
    const full = kind === 'full-quote';
    const panel = document.createElement(full ? 'section' : 'div');
    const original = full ? form.closest('section') : form;
    const display = original.style.display;
    panel.dataset.simulation = kind;
    panel.tabIndex = -1;
    panel.setAttribute('role', 'status');
    function child(parent, tag, text, css, cls) {
      const node = document.createElement(tag);
      node.textContent = text;
      node.style.cssText = css || '';
      if (cls) node.className = cls;
      parent.append(node);
      return node;
    }
    let box = panel;
    if (full) {
      panel.dataset.bg = '#10303A';
      panel.style.cssText = 'background:#10303A;padding:clamp(90px,12vw,190px) clamp(16px,3vw,40px);min-height:70vh;display:flex;align-items:center;color:#EAF2F1';
      box = child(panel, 'div', '', 'max-width:820px;margin:0 auto;text-align:left');
    } else if (kind === 'contact') {
      panel.style.cssText = 'background:#fff;color:#0B1F24;border:1px solid rgba(11,31,36,.12);border-radius:18px;padding:clamp(26px,3vw,42px);margin-top:clamp(36px,4vw,60px);max-width:640px';
    } else {
      panel.style.cssText = 'background:#2C6E7F;color:#EAF2F1;border-radius:22px;padding:clamp(30px,3.4vw,50px);min-height:clamp(300px,32vw,420px);display:flex;flex-direction:column;justify-content:center;gap:14px';
    }
    child(box, 'strong', preview, 'display:block;margin-bottom:16px;font-size:16px;color:#07171B;background:#8FD3DF;padding:10px 14px;border-radius:8px');
    if (copy.heading) child(box, 'div', copy.heading, full ? 'color:#8FD3DF;margin-bottom:22px' : 'font-size:11.5px;letter-spacing:.16em;color:#9FD8E2', full ? 'kicker' : 'kicker-sm');
    const title = full ? 'margin:0;font-size:clamp(32px,4.4vw,68px);line-height:1' :
      kind === 'contact' ? 'font-size:clamp(21px,1.8vw,27px);letter-spacing:-.03em;line-height:1.15' :
      'font-size:clamp(26px,2.6vw,40px);letter-spacing:-.03em;line-height:1.05';
    child(box, full ? 'h1' : 'div', copy.title, title, 'f-display');
    const detail = full ? 'margin:26px 0 0;max-width:56ch;font-size:18px;line-height:1.65;color:#BBD3D6' :
      kind === 'contact' ? 'margin-top:10px;font-size:15px;line-height:1.6;color:#4A6167' :
      'font-size:15.5px;line-height:1.6;color:#CFE6EA;max-width:34ch';
    child(box, full ? 'p' : 'div', copy.detail, detail);
    if (full) {
      const home = child(box, 'a', t('Back to home', "Retour à l'accueil"), 'margin-top:34px;padding:16px 30px;font-size:15.5px', 'pill-ghost-dark');
      home.href = t('/', '/fr');
    }
    const error = child(box, 'details', '', 'margin-top:18px;font-size:14px');
    child(error, 'summary', t('Failure message', "Message d’échec"), 'cursor:pointer');
    child(error, 'p', copy.error);
    const back = child(box, 'button', t('Return to form', 'Retour au formulaire'), 'margin-top:12px;font-size:14px;border:none;text-decoration:underline;cursor:pointer;background:none;color:inherit;padding:0');
    back.type = 'button';
    back.addEventListener('click', () => {
      panel.remove();
      original.style.display = display;
      form.querySelector('input,select,textarea').focus();
    });
    original.style.display = 'none';
    original.after(panel);
    panel.focus({preventScroll: full});
    if (full) window.scrollTo({top: 0, behavior: 'smooth'});
  }

  for (const form of document.querySelectorAll('form[data-form]')) {
    if (form.dataset.form === 'contact') {
      form.addEventListener('input', e => clearError(e.target));
    }
    form.addEventListener('submit', e => {
      e.preventDefault();
      if (form.dataset.form === 'contact' && !validateContact(form)) return;
      simulate(form);
    });
  }
})();
