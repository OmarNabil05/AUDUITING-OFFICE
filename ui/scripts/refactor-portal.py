from pathlib import Path

path = Path(r"D:\AUDUITING OFFICE\ui\modules\pm-client-portal\index.html")
text = path.read_text(encoding="utf-8")

old_start = '<body class="portal-page">'
old_end = '  <script>'

start = text.index(old_start)
end = text.index(old_end)

new_body = '''<body class="module-page">
  <div class="container">
    <header class="page-hero">
      <div class="page-hero-inner">
        <div class="page-hero-icon">📋</div>
        <div class="page-hero-body">
          <div class="page-hero-label">بورتال العملاء</div>
          <h1>مساحة العميل والوسيط</h1>
          <p>رفع الملفات، إرسال الطلبات، ومتابعة الردود والتقارير من مكان واحد</p>
        </div>
      </div>
    </header>

    <div class="status" id="statusBox">جاهز.</div>

    <div class="card">
      <h2>إعدادات الوصول</h2>
      <div class="grid-2">
        <div class="field">
          <label for="apiBase">API Base</label>
          <input id="apiBase" placeholder="http://127.0.0.1:3333" />
        </div>
        <div class="field">
          <label for="clientId">Client ID</label>
          <input id="clientId" type="number" min="1" />
        </div>
        <div class="field">
          <label for="userId">User ID</label>
          <input id="userId" type="number" min="1" />
        </div>
      </div>
    </div>

    <div class="action-bar">
      <button class="btn" id="quickRequestBtn">طلب جديد</button>
      <button class="btn secondary" id="quickUploadBtn">رفع ملف</button>
      <button class="btn secondary" id="refreshAllBtn">تحديث البيانات</button>
    </div>

    <div class="stats-grid">
      <div class="stat-card"><h3>إجمالي الطلبات</h3><div class="number" id="totalRequests">0</div></div>
      <div class="stat-card"><h3>قيد المراجعة</h3><div class="number" id="pendingRequests">0</div></div>
      <div class="stat-card"><h3>التقارير</h3><div class="number" id="totalReports">0</div></div>
      <div class="stat-card"><h3>التنبيهات</h3><div class="number" id="totalNotifications">0</div></div>
    </div>

    <div class="tabs">
      <button class="tab-btn active" data-tab="overview">لوحة البورتال</button>
      <button class="tab-btn" data-tab="uploads">رفع الملفات</button>
      <button class="tab-btn" data-tab="requests">الطلبات والتعليمات</button>
      <button class="tab-btn" data-tab="notifications">التنبيهات والرسائل</button>
      <button class="tab-btn" data-tab="reports">التقارير والمخرجات</button>
    </div>

    <div class="tab-content active" id="overview">
      <div class="card">
        <div class="toolbar">
          <h2>لوحة التحكم</h2>
          <input type="text" id="searchBox" placeholder="ابحث في الطلبات أو التقارير أو الإشعارات..." />
        </div>
        <div class="grid-2">
          <div>
            <h3 class="text-sm font-semibold text-text mb-3">آخر الطلبات</h3>
            <div class="list" id="recentRequests"></div>
          </div>
          <div>
            <h3 class="text-sm font-semibold text-text mb-3">آخر التعليمات</h3>
            <div class="list" id="recentNotifications"></div>
          </div>
        </div>
      </div>
    </div>

    <div class="tab-content" id="uploads">
      <div class="card">
        <div class="toolbar">
          <h2>رفع الصور والملفات</h2>
          <button class="btn secondary" id="clearUploadsBtn">مسح القائمة</button>
        </div>
        <div class="grid-2">
          <div>
            <div class="dropzone">
              <strong class="block text-text mb-2">اسحب الملفات أو اخترها</strong>
              <small class="block text-muted mb-3">سيتم رفع الملف إلى مجلد عام داخل النظام وإرجاع رابط مباشر يمكن إرفاقه بالطلب أو التقرير.</small>
              <input type="file" id="uploadInput" accept="image/*,.pdf,.doc,.docx,.xlsx,.xls,.ppt,.pptx,.txt" multiple />
              <button class="btn stack-top-lg" id="uploadBtn" type="button">رفع الملفات</button>
            </div>
            <div class="status" id="uploadStatus">لم يتم اختيار ملفات بعد.</div>
          </div>
          <div>
            <h3 class="text-sm font-semibold text-text mb-3">الملفات المرفوعة</h3>
            <div class="preview-list sidebar-scroll" id="uploadPreviewList">
              <div class="empty">لا توجد ملفات مرفوعة حتى الآن.</div>
            </div>
          </div>
        </div>
      </div>
    </div>

    <div class="tab-content" id="requests">
      <div class="card">
        <div class="toolbar">
          <h2>الطلبات والتعليمات</h2>
          <button class="btn secondary" id="refreshRequestsBtn">تحديث الطلبات</button>
        </div>
        <div class="grid-2">
          <div>
            <h3 class="text-sm font-semibold text-text mb-3">إرسال طلب أو تعليمات</h3>
            <form id="requestForm" class="grid-2">
              <div class="field">
                <label for="requestType">نوع الطلب</label>
                <select id="requestType">
                  <option value="instruction">تعليمات</option>
                  <option value="inquiry">استفسار</option>
                  <option value="support">دعم</option>
                  <option value="document">مستند</option>
                  <option value="complaint">ملاحظة / شكوى</option>
                </select>
              </div>
              <div class="field">
                <label for="requestPriority">الأولوية</label>
                <select id="requestPriority">
                  <option value="low">منخفضة</option>
                  <option value="normal" selected>عادية</option>
                  <option value="high">عالية</option>
                </select>
              </div>
              <div class="field field-span">
                <label for="requestTitle">العنوان</label>
                <input id="requestTitle" placeholder="مثال: تحديث عقد، إصدار تقرير، مراجعة صورة مستند" required />
              </div>
              <div class="field field-span">
                <label for="requestDescription">الوصف / التعليمات</label>
                <textarea id="requestDescription" placeholder="اكتب ما تحتاجه بالتفصيل..." required></textarea>
              </div>
              <div class="field field-span">
                <label for="requestAttachment">مرفق للطلب (اختياري)</label>
                <input id="requestAttachment" type="file" accept="image/*,.pdf,.doc,.docx,.xlsx,.xls,.csv,.txt" />
              </div>
              <div class="field field-span">
                <label for="requestDriveLink">رابط Google Drive (اختياري)</label>
                <input id="requestDriveLink" placeholder="https://drive.google.com/..." />
              </div>
              <div class="field field-span">
                <label for="requestContactEmail">البريد المطلوب التواصل عليه (اختياري)</label>
                <input id="requestContactEmail" type="email" placeholder="client@example.com" />
              </div>
              <div class="field field-span">
                <button class="btn" type="submit">إرسال الطلب</button>
              </div>
            </form>
          </div>
          <div>
            <h3 class="text-sm font-semibold text-text mb-3">سجل الطلبات</h3>
            <div class="list" id="requestsList"></div>
          </div>
        </div>
      </div>
    </div>

    <div class="tab-content" id="notifications">
      <div class="card">
        <div class="toolbar">
          <h2>التنبيهات والرسائل</h2>
          <button class="btn secondary" id="refreshNotificationsBtn">تحديث الرسائل</button>
        </div>
        <div class="grid-2 stack-top-lg">
          <div>
            <h3 class="text-sm font-semibold text-text mb-3">إنشاء بيانات دخول للعميل</h3>
            <form id="clientAccessForm" class="grid-2">
              <div class="field">
                <label for="accessFullName">اسم العميل</label>
                <input id="accessFullName" placeholder="الاسم الكامل" required />
              </div>
              <div class="field">
                <label for="accessUsername">اسم المستخدم</label>
                <input id="accessUsername" placeholder="username" required />
              </div>
              <div class="field">
                <label for="accessEmail">البريد الإلكتروني</label>
                <input id="accessEmail" type="email" placeholder="name@example.com" />
              </div>
              <div class="field">
                <label for="accessPhone">رقم الهاتف</label>
                <input id="accessPhone" placeholder="05xxxxxxxx" />
              </div>
              <div class="field field-span">
                <label for="accessPassword">كلمة مرور مؤقتة (اختياري)</label>
                <input id="accessPassword" placeholder="لو تُركت فارغة سيتم توليد كلمة مرور تلقائيًا" />
              </div>
              <div class="field field-span">
                <button class="btn" type="submit">إنشاء حساب العميل</button>
              </div>
            </form>
            <div class="status stack-top" id="clientAccessStatus">استخدم هذه الأداة لإنشاء يوزر وباسورد وإرسالها للعميل.</div>
          </div>
          <div>
            <h3 class="text-sm font-semibold text-text mb-3">نص جاهز للإرسال للعميل</h3>
            <textarea id="shareMessageBox" class="textarea-tall" readonly>سيظهر هنا النص الجاهز بعد إنشاء الحساب.</textarea>
            <div class="inline-actions">
              <button class="btn secondary" id="copyShareMsgBtn" type="button">نسخ النص</button>
            </div>
          </div>
        </div>
        <div class="list stack-top-lg" id="notificationsList"></div>
      </div>
    </div>

    <div class="tab-content" id="reports">
      <div class="card">
        <div class="toolbar">
          <h2>التقارير والمخرجات</h2>
          <button class="btn secondary" id="refreshReportsBtn">تحديث التقارير</button>
        </div>
        <div class="grid-2">
          <div>
            <h3 class="text-sm font-semibold text-text mb-3">تقارير العميل</h3>
            <div class="list" id="reportsList"></div>
          </div>
          <div>
            <h3 class="text-sm font-semibold text-text mb-3">خط سير العمل</h3>
            <div class="notice-box" id="workflowTimeline"></div>
          </div>
        </div>
      </div>
    </div>
  </div>

'''

text = text[:start] + new_body + text[end:]

replacements = [
    ("document.querySelectorAll('.tab')", "document.querySelectorAll('.tab-btn')"),
    ("document.querySelectorAll('.portal-section')", "document.querySelectorAll('.tab-content')"),
    ("document.getElementById(tabId + 'Section')", "document.getElementById(tabId)"),
    ("document.querySelectorAll('.tab').forEach", "document.querySelectorAll('.tab-btn').forEach"),
    ('class="portal-item"', 'class="list-item"'),
    ('class="portal-item-top"', 'class="list-item-top"'),
    ('class="portal-notice"', 'class="notice-box"'),
    ('style="margin:12px 0 0;"', 'class="inline-actions stack-top"'),
    ('style="margin-top:10px;"', 'class="stack-top"'),
    ('style="margin-top:12px;"', 'class="stack-top"'),
    ('style="margin-top:12px; display:flex; gap:10px; flex-wrap:wrap;"', 'class="inline-actions"'),
    ('style="text-decoration:none;"', 'class="btn-link"'),
    ('style="text-decoration:none; display:inline-flex; align-items:center;"', 'class="btn secondary btn-sm"'),
]

for old, new in replacements:
    text = text.replace(old, new)

path.write_text(text, encoding="utf-8")
print("portal refactored")
