# Project3 — Django 博客（Blog + Protected Blog）

> 深圳大学《Python 程序设计》课程实验：**19-1 Blog** 与 **19-5 Protected Blog**。
> 项目名按要求设为 **Project3**，应用名为 **blogs**。本项目完成“所有人公开阅读、注册用户才能写作、只有作者本人才能编辑”的完整博客。

[![Python](https://img.shields.io/badge/Python-3.14.5-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Django](https://img.shields.io/badge/Django-5.2.20-0C4B33?logo=django&logoColor=white)](https://www.djangoproject.com/)
[![Tests](https://img.shields.io/badge/tests-43%20passed-1F4D3F)](#测试与证据)

<p align="center">
  <img src="report/figs/home.png" alt="Project3 公共首页" width="92%">
</p>

实验报告：[report/main.pdf](report/main.pdf) · 报告源码：[report/main.tex](report/main.tex) · Overleaf 上传包：[report_overleaf.zip](report_overleaf.zip) · 仓库：<https://github.com/ZhiliHe/Project3>

---

## 功能完成情况

| 任务 | 题目要求 | 本项目实现 |
|---|---|---|
| 19-1 | 新建 Django 项目并创建 `blogs` 应用 | 项目配置 `Project3`，应用 `blogs` |
| 19-1 | 创建 `BlogPost`，包含 `title`、`text`、`date_added` | `blogs/models.py`，另有 `owner` 作者外键 |
| 19-1 | 创建 superuser，并用 admin 站点发布帖子 | `seed_demo` 创建 superuser `admin`；在 admin 后台实际新增并管理帖子，见[后台截图](report/figs/admin.png) |
| 19-1 | 首页展示全部帖子，按时间顺序排列 | 公共首页按 `-date_added, -pk` 倒序，显示全部帖子 |
| 19-1 | 新建帖子表单与编辑帖子表单 | 两个独立表单页与两个 `ModelForm`，见[新建](report/figs/create.png) / [编辑](report/figs/edit.png) |
| 19-1 | 实际填写表单验证能工作 | 浏览器中由 `alice` 新建并编辑帖子；自动化测试覆盖成功与失败路径 |
| 19-5 | 每篇帖子绑定一个用户 | `owner = ForeignKey(User, on_delete=CASCADE, related_name="blog_posts")` |
| 19-5 | 所有帖子公开可读 | 首页和详情页不要求登录；匿名访问为 200 |
| 19-5 | 只有注册用户能新建和编辑 | 两个视图都有 `@login_required`；未登录访问得到 302 并带回跳地址 |
| 19-5 | 编辑前确认是作者本人 | `post_edit` 在绑定表单**之前**比较 `post.owner_id` 与 `request.user.id`，不是作者则 403 |
| 额外完成 | 更好的可用性与安全边界 | 自助注册、登录/登出、作者编辑入口、定制 403 页、后台搜索/筛选、数据迁移回填、种子数据 |

### 权限一览

| 访问者 | 首页 / 详情 | 新建帖子 | 编辑帖子 |
|---|---|---|---|
| 未登录访客 | 200，正常阅读 | 302 → 登录页，并保留 `next` | 302 → 登录页，不读取或修改表单 |
| 已登录普通用户 | 200 | 200，保存时以服务端 `request.user` 作为作者 | 仅自己的帖子可以编辑；他人的帖子返回 403 |
| 已登录作者 | 200 | 同上 | 可编辑自己的帖子；`owner` 不在表单字段中，提交伪造字段无效 |
| superuser | 200 | 在站点前台同样需要登录 | 站点前台只编辑自己的帖子；如需管理他人帖子请使用 `/admin/` |

详细的 HTTP 状态与越权断言见 [report/test-output.txt](report/test-output.txt) 和 [report/verification.md](report/verification.md)。

---

## 关键实现

### 数据模型与迁移

```python
class BlogPost(models.Model):
    title = models.CharField(max_length=200)
    text = models.TextField()
    date_added = models.DateTimeField(auto_now_add=True)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="blog_posts",
    )

    class Meta:
        ordering = ["-date_added", "-pk"]
```

- `0001_initial` 对应 19-1，建立 `title`、`text`、`date_added`。
- `0002_blogpost_owner` 对应 19-5：先加可空外键，再用 `RunPython` 为已有帖子回填作者，最后改为非空。优先使用已有 superuser，其次任意已有用户；若完全没有用户，则创建一个不可登录的 `legacy_author` 占位账号，避免升级已有数据库失败。
- 删除用户时由 `CASCADE` 删除其名下帖子；`seed_demo` 负责生成演示账号与种子帖。

### 作者保护

`blogs/views.py` 中的关键顺序是：

```python
@login_required
def post_create(request):
    ...
    post = form.save(commit=False)
    post.owner = request.user          # 作者来自服务端会话
    post.save()


@login_required
def post_edit(request, pk):
    post = get_object_or_404(
        BlogPost.objects.select_related("owner"), pk=pk
    )
    if post.owner_id != request.user.id:   # 先判归属，再绑定表单
        raise PermissionDenied("You can only edit posts that you wrote.")

    if request.method == "POST":
        form = BlogPostEditForm(request.POST, instance=post)
        if form.is_valid():
            form.save()
            ...
```

- 表单字段只有 `title`、`text`；即使手动提交 `owner=...`，也会被表单忽略。
- 非作者无论 GET 还是 POST 都在表单校验前得到 403；自定义 `403.html` 不反射异常详情。
- `select_related("owner")` 避免首页和详情页的 N+1 查询。
- 模板默认自动转义标题与正文；测试覆盖 `<script>` 注入。

### 界面

- 手写响应式 CSS（无外部字体、CDN 或 JavaScript 依赖），配色为纸张米色、墨绿与陶土红。
- 公共首页、详情页、新建/编辑表单、登录、注册和 403 页面都使用同一套布局与导航。
- 登录后，只有作者本人能在详情页看到 “Edit this post” 按钮；服务端仍会独立复核权限。
- 后台 `/admin/` 注册 `BlogPostAdmin`：列表显示标题、作者、时间，支持按作者/时间筛选、全文搜索，`date_added` 只读。

---

## 截图

| 公共首页（未登录） | 登录页 |
|:---:|:---:|
| ![公共首页](report/figs/home.png) | ![登录页](report/figs/login.png) |
| **新建帖子（alice 已填写）** | **编辑帖子（字段回填）** |
| ![新建帖子](report/figs/create.png) | ![编辑帖子](report/figs/edit.png) |
| **越权编辑：bob 得到 403** | **admin 后台新增帖子成功** |
| ![越权编辑 403](report/figs/denied.png) | ![后台列表](report/figs/admin.png) |

> 截图日期为 2026-12-27（Asia/Shanghai）。最终本地演示库有 3 个用户、6 篇帖子：其中 4 篇来自 `seed_demo`，`alice` 通过成员表单新增并修改了 1 篇，`admin` 通过 Django admin 新增了 1 篇。截图原始尺寸为 1440×1000。

---

## 快速开始

环境：**Python 3.14.5**、**Django 5.2.20**、SQLite（Django 自带驱动）。无其他运行依赖。依赖清单见 [requirements.txt](requirements.txt)。

### Windows PowerShell

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

若不便激活虚拟环境，也可以直接使用：

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py seed_demo
.\.venv\Scripts\python.exe manage.py runserver
```

打开 <http://127.0.0.1:8000/>。macOS/Linux 下把激活命令改为 `source .venv/bin/activate` 即可。

### 本地演示账号

| 用户名 | 密码 | 角色 |
|---|---|---|
| `admin` | `BlogAdmin!2026` | superuser / staff，可登录 `/admin/` |
| `alice` | `BlogUser!2026` | 普通注册用户，可写自己的帖子 |
| `bob` | `BlogUser!2026` | 普通注册用户，用于验证“不能编辑别人的帖子” |

> 这些是仅供本地课程演示的固定账号，不是生产凭据。`seed_demo` 只在账号**第一次创建**时设置密码；如果同名账号已存在，不会覆盖密码，也不会提升其权限。用于正式环境前请改密码并关闭 `DEBUG`。

无需演示数据时，可以跳过 `seed_demo`，或自行执行 `python manage.py createsuperuser`。

### 环境变量（可选）

`Project3/settings.py` 支持通过环境变量覆盖本地默认值：

| 变量 | 默认值 | 说明 |
|---|---|---|
| `DJANGO_SECRET_KEY` | 仅用于本地演示的 `django-insecure-...` 字符串 | 部署时务必替换 |
| `DJANGO_DEBUG` | `true` | 部署时设为 `false` |
| `DJANGO_ALLOWED_HOSTS` | `127.0.0.1,localhost,testserver` | 逗号分隔 |

本项目按课程作业范围保留 SQLite 和开发配置；生产部署所需静态文件收集、HTTPS、Cookie 安全项等未包含在内。

---

## 路由

| 路径 | 名称 | 权限 | 作用 |
|---|---|---|---|
| `/` | `blogs:home` | 公开 | 全部帖子，新帖在前 |
| `/post/<pk>/` | `blogs:post_detail` | 公开 | 帖子详情 |
| `/post/new/` | `blogs:post_create` | 登录 | 新建帖子并绑定当前用户 |
| `/post/<pk>/edit/` | `blogs:post_edit` | 登录 + 作者本人 | 编辑帖子；非作者 403 |
| `/accounts/login/` | `login` | 公开 | 登录 |
| `/accounts/logout/` | `logout` | POST | 退出登录 |
| `/accounts/signup/` | `signup` | 公开 | 注册并自动登录 |
| `/admin/` | Django admin | staff | 后台管理全部帖子与用户 |

---

## 项目结构

```text
Project3/
├── Project3/                 # 项目配置（settings / urls / wsgi / asgi）
├── blogs/
│   ├── models.py             # BlogPost + owner 外键
│   ├── forms.py              # BlogPostCreateForm / BlogPostEditForm / SignupForm
│   ├── views.py              # 公共列表/详情、登录保护的新建/编辑、注册、403
│   ├── admin.py              # 后台注册与列表配置
│   ├── urls.py               # 博客路由
│   ├── migrations/           # 0001_initial、0002_blogpost_owner（含数据回填）
│   ├── templates/            # 首页、详情、表单、登录、注册模板
│   ├── static/blogs/         # 手写 CSS 与 favicon
│   ├── management/commands/  # seed_demo
│   ├── tests.py              # 模型/表单/页面/权限/admin/seed 测试
│   └── test_migrations.py    # 旧数据回填迁移测试
├── templates/403.html        # 友好的越权页
├── report/                   # XeLaTeX 报告、截图、测试输出、验证记录
├── report_overleaf.zip       # 可直接上传 Overleaf 的报告包
├── requirements.txt
├── .gitignore / .gitattributes
└── manage.py
```

关键文件：[views.py](blogs/views.py) · [models.py](blogs/models.py) · [forms.py](blogs/forms.py) · [tests.py](blogs/tests.py) · [seed_demo.py](blogs/management/commands/seed_demo.py)

---

## 测试与证据

```powershell
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test
```

本次交付的验证结果：

| 检查 | 结果 |
|---|---|
| Python / Django | Python 3.14.5 / Django 5.2.20 |
| `manage.py check` | `System check identified no issues (0 silenced).` |
| `manage.py makemigrations --check --dry-run` | `No changes detected` |
| 迁移状态 | `[X] 0001_initial`、`[X] 0002_blogpost_owner` |
| 自动测试 | **43 / 43 通过**（用时 0.762 s） |
| 浏览器手动验证 | alice 新建 + 编辑成功；bob 越权 GET 得到 403；admin 后台新增成功 |
| 种子命令 | 第二次运行不会重复创建帖子（幂等） |

测试类别与数量：模型 5、表单 6、公开页面 7、身份与作者权限 11、注册/会话 6、admin 3、seed 3、迁移 2。完整输出见 [report/test-output.txt](report/test-output.txt)，带步骤的验证记录见 [report/verification.md](report/verification.md)。

### 报告截图的手工复现步骤

1. 清空本地数据库后执行 `python manage.py migrate` 与 `python manage.py seed_demo`，得到 3 个用户、4 篇帖子。
2. 以 `alice` 登录，新建标题为 **Field notes from a first publish** 的帖子；发布成功提示为 “Your post has been published.”。再进入编辑页修改正文，保存提示为 “Your changes have been saved.”。
3. 退出后以 `bob` 登录，访问该帖的 `/post/<id>/edit/`，应得到 403 “This story is yours to read, not to rewrite.”。
4. 退出后进入 `/admin/`，以 `admin` 登录，在 **Blog posts → Add blog post** 新增 **A short note from the admin desk**，作者选 `admin`；成功提示为 “The blog post … was added successfully.”。
5. 退出后以匿名身份打开首页，此时应显示全部 6 篇帖子，最新在前。

---

## 实验报告

- 编译版 PDF：[report/main.pdf](report/main.pdf)
- XeLaTeX 源码：[report/main.tex](report/main.tex)
- 报告说明：[report/README.md](report/README.md)
- 验证记录：[report/verification.md](report/verification.md)
- 原始测试输出：[report/test-output.txt](report/test-output.txt)

报告严格按深圳大学实验报告模板的五节结构组织：**Objectives → Overview → Implementations → Results → Discussion**；正文恰好 **5 页**（封面、正文、批阅页合计 7 页），源码使用 **XeLaTeX**。`report_overleaf.zip` 已包含 `main.tex` 与全部图片；上传后可在 Overleaf 的 Menu → Compiler 选择 **XeLaTeX** 并 Recompile。

---

## 已知边界与可继续改进

- 首页当前一次加载全部帖子；帖子很多时应加分页（Django `Paginator` / `ListView`）。
- 当前 SQLite + 开发服务器适合课程演示；生产环境可换 PostgreSQL，关闭 `DEBUG`，加入 HTTPS、安全 Cookie、`collectstatic` 与部署检查。
- 站点前台对 superuser 同样执行“只能编辑自己的帖子”，这是为了统一作者规则；后台 `/admin/` 仍可管理全部帖子。
- 演示数据固定 4 篇种子帖；报告截图中的另外 2 篇来自手动表单验证，步骤已在上文给出。
- 可以继续扩展：帖子删除、草稿/发布状态、标签与搜索、密码重置、审计日志、更多端到端测试。

---

## 提交与许可

- 仓库：<https://github.com/ZhiliHe/Project3>
- 提交记录保留在本仓库的 Git 历史中；代码、依赖、演示数据生成方法、测试与报告源码均已版本化。
- 本项目为课程作业实现，未复制第三方项目代码。Django 框架按其 BSD 许可使用。
