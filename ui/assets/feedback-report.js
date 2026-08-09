/**
 * Shared employee problem-report form (modal + /report-problem).
 * Submits to POST /api/pm/problems when available.
 */
(function (global) {
  'use strict';

  var APP_VERSION = '2.0.0';
  var API_PATH = '/api/pm/problems';

  var MSG = {
    needDescription: 'يرجى كتابة وصف المشكلة',
    needImage: 'يرجى اختيار صورة فقط',
    success: 'تم إرسال البلاغ بنجاح',
    fail: 'تعذر إرسال البلاغ. حاول مرة أخرى.',
    unavailable: 'خدمة إرسال البلاغات غير متاحة حالياً. يرجى المحاولة لاحقاً.',
    unauthorized: 'انتهت جلستك. يرجى تسجيل الدخول مرة أخرى.',
    submitting: 'جاري الإرسال...',
    submitLabel: 'إرسال البلاغ'
  };

  function apiBase() {
    try {
      return (localStorage.getItem('pm_api_base') || global.location.origin || 'http://127.0.0.1:3333').trim();
    } catch (e) {
      return global.location.origin || 'http://127.0.0.1:3333';
    }
  }

  function authToken() {
    try {
      return localStorage.getItem('pm_auth_token') || '';
    } catch (e) {
      return '';
    }
  }

  function collectContext(extraPage) {
    var user = {};
    try {
      user = JSON.parse(localStorage.getItem('pm_auth_user') || '{}');
    } catch (e) {}
    var moduleName = '';
    try {
      moduleName = localStorage.getItem('pm_last_module') || '';
    } catch (e) {}
    return {
      employeeId: user.employee_id || null,
      userId: user.user_id || null,
      username: user.username || null,
      fullName: user.full_name || null,
      roleCode: user.role_code || null,
      appVersion: APP_VERSION,
      currentPage: extraPage || moduleName || (global.location.pathname || '/'),
      timestamp: new Date().toISOString(),
      userAgent: navigator.userAgent || '',
      language: navigator.language || '',
      screen: {
        width: window.screen && screen.width,
        height: window.screen && screen.height,
        innerWidth: window.innerWidth,
        innerHeight: window.innerHeight
      }
    };
  }

  /**
   * @param {{description:string,type:string,priority:string,screenshot:File|null,context:object}} payload
   * @returns {Promise<{ok:boolean,notImplemented?:boolean,unauthorized?:boolean,error?:string,problemId?:*}>}
   */
  function submitToApi(payload) {
    var fd = new FormData();
    fd.append('description', payload.description || '');
    fd.append('type', payload.type || 'bug');
    fd.append('priority', payload.priority || 'normal');
    if (payload.screenshot) {
      fd.append('screenshot', payload.screenshot, payload.screenshot.name || 'screenshot.png');
    }
    try {
      fd.append('context', JSON.stringify(payload.context || {}));
    } catch (e) {
      fd.append('context', '{}');
    }

    var headers = {};
    var token = authToken();
    if (token) headers['Authorization'] = 'Bearer ' + token;

    return fetch(apiBase() + API_PATH, {
      method: 'POST',
      headers: headers,
      body: fd
    }).then(function (res) {
      if (res.status === 404 || res.status === 405) {
        return { ok: false, notImplemented: true, error: 'unavailable' };
      }
      if (res.status === 401 || res.status === 403) {
        return { ok: false, unauthorized: true, error: 'unauthorized' };
      }
      return res.text().then(function (text) {
        var data = null;
        if (text) {
          try { data = JSON.parse(text); } catch (e) { data = null; }
        }
        if (!res.ok) {
          return { ok: false, error: 'fail', status: res.status };
        }
        return {
          ok: true,
          problemId: data && (data.problemId != null ? data.problemId : data.ProblemId)
        };
      });
    }).catch(function () {
      return { ok: false, error: 'network' };
    });
  }

  function formHtml(opts) {
    var showCancel = !!(opts && opts.showCancel);
    return (
      '<form id="fbForm" novalidate>' +
        '<div class="form-group">' +
          '<label for="fbDescription">وصف المشكلة *</label>' +
          '<textarea id="fbDescription" rows="5" required placeholder="اكتب المشكلة التي واجهتك بالتفصيل..." style="min-height:7.5rem;"></textarea>' +
        '</div>' +
        '<div class="form-group">' +
          '<label for="fbScreenshot">لقطة شاشة (اختياري)</label>' +
          '<input type="file" id="fbScreenshot" accept="image/*" />' +
          '<div id="fbPreviewBox" hidden style="margin-top:0.75rem;">' +
            '<img id="fbPreviewImg" alt="معاينة الصورة" style="max-height:10rem;width:auto;max-width:100%;border-radius:8px;border:1px solid var(--border,#30363d);" />' +
            '<div class="actions" style="margin-top:0.5rem;">' +
              '<button type="button" class="btn btn-secondary btn-sm" id="fbRemoveScreenshot">إزالة الصورة</button>' +
            '</div>' +
          '</div>' +
        '</div>' +
        '<div class="grid-2" style="gap:0.75rem;">' +
          '<div class="form-group" style="margin-bottom:0;">' +
            '<label for="fbType">نوع البلاغ</label>' +
            '<select id="fbType">' +
              '<option value="bug">مشكلة / خطأ</option>' +
              '<option value="suggestion">اقتراح</option>' +
              '<option value="improvement">تحسين</option>' +
              '<option value="other">أخرى</option>' +
            '</select>' +
          '</div>' +
          '<div class="form-group" style="margin-bottom:0;">' +
            '<label for="fbPriority">الأولوية</label>' +
            '<select id="fbPriority">' +
              '<option value="normal">عادي</option>' +
              '<option value="important">مهم</option>' +
              '<option value="urgent">عاجل</option>' +
            '</select>' +
          '</div>' +
        '</div>' +
        '<div id="fbFormMsg" class="status" hidden style="margin-top:0.85rem;"></div>' +
        '<div class="actions" style="margin-top:1rem;justify-content:flex-end;">' +
          (showCancel ? '<button type="button" class="btn btn-secondary" id="fbCancel">إلغاء</button>' : '') +
          '<button type="submit" class="btn btn-primary" id="fbSubmit" style="display:inline-flex;align-items:center;gap:0.5rem;">' +
            '<span id="fbSubmitSpin" hidden aria-hidden="true" style="width:1rem;height:1rem;border-radius:9999px;border:2px solid rgba(255,255,255,0.3);border-top-color:#fff;animation:fb-spin 0.7s linear infinite;"></span>' +
            '<span id="fbSubmitLabel">' + MSG.submitLabel + '</span>' +
          '</button>' +
        '</div>' +
      '</form>'
    );
  }

  function qs(root, id) {
    return root.querySelector('#' + id);
  }

  function setMsg(el, text, kind) {
    if (!el) return;
    el.textContent = text || '';
    el.className = 'status' + (kind === 'ok' ? ' ok' : kind === 'err' ? ' err' : '');
    el.hidden = !text;
  }

  function clearScreenshot(root, state, keepInput) {
    state.screenshotFile = null;
    if (state.previewUrl) {
      try { URL.revokeObjectURL(state.previewUrl); } catch (e) {}
    }
    state.previewUrl = null;
    if (!keepInput) {
      var input = qs(root, 'fbScreenshot');
      if (input) input.value = '';
    }
    var box = qs(root, 'fbPreviewBox');
    var img = qs(root, 'fbPreviewImg');
    if (img) img.removeAttribute('src');
    if (box) box.hidden = true;
  }

  function resetForm(root, state) {
    var form = qs(root, 'fbForm');
    if (form) form.reset();
    clearScreenshot(root, state);
    setMsg(qs(root, 'fbFormMsg'), '', '');
  }

  function setSubmitting(root, on) {
    var btn = qs(root, 'fbSubmit');
    var cancel = qs(root, 'fbCancel');
    var spin = qs(root, 'fbSubmitSpin');
    var label = qs(root, 'fbSubmitLabel');
    if (btn) {
      btn.disabled = !!on;
      btn.setAttribute('aria-busy', on ? 'true' : 'false');
    }
    if (cancel) cancel.disabled = !!on;
    if (spin) spin.hidden = !on;
    if (label) label.textContent = on ? MSG.submitting : MSG.submitLabel;
  }

  /**
   * Mount shared form into a container.
   * @param {HTMLElement} mountEl
   * @param {{mode:'modal'|'page', showCancel?:boolean, onSuccess?:Function, onCancel?:Function, contextPage?:string}} options
   */
  function mount(mountEl, options) {
    if (!mountEl) return null;
    options = options || {};
    var showCancel = options.showCancel != null ? options.showCancel : options.mode === 'modal';
    mountEl.innerHTML = formHtml({ showCancel: showCancel });

    var state = { screenshotFile: null, previewUrl: null, submitting: false };
    var root = mountEl;

    var screenshot = qs(root, 'fbScreenshot');
    if (screenshot) {
      screenshot.addEventListener('change', function (e) {
        var file = e.target.files && e.target.files[0];
        if (!file) return;
        if (!/^image\//i.test(file.type)) {
          setMsg(qs(root, 'fbFormMsg'), MSG.needImage, 'err');
          e.target.value = '';
          return;
        }
        clearScreenshot(root, state, true);
        state.screenshotFile = file;
        state.previewUrl = URL.createObjectURL(file);
        var img = qs(root, 'fbPreviewImg');
        var box = qs(root, 'fbPreviewBox');
        if (img) img.src = state.previewUrl;
        if (box) box.hidden = false;
        setMsg(qs(root, 'fbFormMsg'), '', '');
      });
    }

    var removeBtn = qs(root, 'fbRemoveScreenshot');
    if (removeBtn) {
      removeBtn.addEventListener('click', function () {
        clearScreenshot(root, state);
      });
    }

    var cancelBtn = qs(root, 'fbCancel');
    if (cancelBtn && typeof options.onCancel === 'function') {
      cancelBtn.addEventListener('click', function () {
        if (state.submitting) return;
        options.onCancel();
      });
    }

    var form = qs(root, 'fbForm');
    if (form) {
      form.addEventListener('submit', function (e) {
        e.preventDefault();
        if (state.submitting) return;

        var description = ((qs(root, 'fbDescription') && qs(root, 'fbDescription').value) || '').trim();
        if (!description) {
          setMsg(qs(root, 'fbFormMsg'), MSG.needDescription, 'err');
          qs(root, 'fbDescription') && qs(root, 'fbDescription').focus();
          return;
        }

        var payload = {
          description: description,
          type: (qs(root, 'fbType') && qs(root, 'fbType').value) || 'bug',
          priority: (qs(root, 'fbPriority') && qs(root, 'fbPriority').value) || 'normal',
          screenshot: state.screenshotFile || null,
          context: collectContext(options.contextPage)
        };

        state.submitting = true;
        setSubmitting(root, true);
        setMsg(qs(root, 'fbFormMsg'), '', '');

        submitToApi(payload)
          .then(function (res) {
            if (res && res.ok) {
              setMsg(qs(root, 'fbFormMsg'), MSG.success, 'ok');
              if (typeof options.onSuccess === 'function') {
                options.onSuccess(res);
              } else {
                resetForm(root, state);
              }
              return;
            }
            if (res && res.notImplemented) {
              setMsg(qs(root, 'fbFormMsg'), MSG.unavailable, 'err');
              return;
            }
            if (res && res.unauthorized) {
              setMsg(qs(root, 'fbFormMsg'), MSG.unauthorized, 'err');
              setTimeout(function () {
                global.location.replace('/login');
              }, 1200);
              return;
            }
            setMsg(qs(root, 'fbFormMsg'), MSG.fail, 'err');
          })
          .finally(function () {
            state.submitting = false;
            setSubmitting(root, false);
          });
      });
    }

    return {
      reset: function () { resetForm(root, state); },
      focus: function () {
        var desc = qs(root, 'fbDescription');
        if (desc) desc.focus();
      },
      destroy: function () {
        clearScreenshot(root, state);
        mountEl.innerHTML = '';
      }
    };
  }

  function initModal() {
    var openBtn = document.getElementById('btnReportProblem');
    var overlay = document.getElementById('feedbackModal');
    var mountEl = document.getElementById('fbModalMount');
    if (!openBtn || !overlay || !mountEl) return;

    var controller = null;

    function closeModal() {
      overlay.classList.remove('show');
      overlay.setAttribute('aria-hidden', 'true');
      document.body.classList.remove('overflow-hidden');
      if (controller) {
        controller.reset();
      }
    }

    function openModal() {
      if (!controller) {
        controller = mount(mountEl, {
          mode: 'modal',
          showCancel: true,
          contextPage: (function () {
            try { return localStorage.getItem('pm_last_module') || '/'; } catch (e) { return '/'; }
          })(),
          onCancel: closeModal,
          onSuccess: function () {
            setTimeout(closeModal, 900);
          }
        });
      } else {
        controller.reset();
      }
      overlay.classList.add('show');
      overlay.setAttribute('aria-hidden', 'false');
      document.body.classList.add('overflow-hidden');
      if (controller) controller.focus();
    }

    openBtn.addEventListener('click', openModal);
    overlay.addEventListener('click', function (e) {
      if (e.target === overlay) closeModal();
    });
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && overlay.classList.contains('show')) closeModal();
    });
  }

  function initPage() {
    var mountEl = document.getElementById('fbPageMount');
    if (!mountEl) return;
    if (!authToken()) {
      global.location.replace('/login');
      return;
    }
    var controller = null;
    controller = mount(mountEl, {
      mode: 'page',
      showCancel: false,
      contextPage: '/report-problem',
      onSuccess: function () {
        setTimeout(function () {
          if (controller) controller.reset();
        }, 1500);
      }
    });
  }

  function boot() {
    initModal();
    initPage();
  }

  global.PMFeedback = {
    submit: submitToApi,
    collectContext: collectContext,
    mount: mount,
    open: function () {
      var btn = document.getElementById('btnReportProblem');
      if (btn) btn.click();
      else if (global.location.pathname !== '/report-problem') {
        global.location.href = '/report-problem';
      }
    }
  };

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', boot);
  } else {
    boot();
  }
})(window);
