# Project3 验证记录

验证日期：2026-12-27（Asia/Shanghai）  
工作目录：`C:\Users\hhzzll\Downloads\project3-web`

## 1. 环境

| 项目 | 实测值 |
|---|---|
| Python | 3.14.5 |
| Django | 5.2.20 |
| 数据库 | SQLite（Django 自带） |
| 依赖安装 | `.venv` + `requirements.txt`（仅 `Django==5.2.20`） |

## 2. 自动检查

| 命令 | 结果 |
|---|---|
| `python manage.py check` | `System check identified no issues (0 silenced).` |
| `python manage.py makemigrations --check --dry-run` | `No changes detected` |
| `python manage.py showmigrations blogs` | `[X] 0001_initial`、`[X] 0002_blogpost_owner` |
| `python manage.py seed_demo`（第二次） | 用户新增 0、帖子新增 0，确认幂等 |
| `python manage.py test -v 2` | `Ran 43 tests in 0.762s`，`OK`，退出码 0 |

完整测试输出见 [test-output.txt](test-output.txt)。

### 测试覆盖摘要

| 类别 | 数量 | 代表性断言 |
|---|---:|---|
| 模型 | 5 | `date_added` 自动写入、默认倒序、级联删除、`get_absolute_url` |
| 表单 | 6 | 只暴露 `title`/`text`、`owner` 不可提交、去空白、必填与长度校验 |
| 公开页面 | 7 | 首页和详情无需登录、全部帖子倒序、404、HTML 转义、空列表提示 |
| 身份与作者权限 | 11 | 未登录 302 到登录页并保留 `next`；创建自动绑定作者；非作者 GET/POST 均 403 且数据不变；superuser 前台仍遵循作者规则 |
| 注册与会话 | 6 | 注册后自动登录、重复用户名/密码不一致、`next` 回跳、登出仅接受 POST |
| Django admin | 3 | 非 staff 被重定向、列表显示帖子和作者、新增表单包含 owner 字段 |
| 种子命令 | 3 | 3 用户/4 帖、幂等、已有账号密码不被覆盖 |
| 迁移 | 2 | 0001→0002 回填：优先复用已有用户；空库时创建不可登录的占位作者 |

## 3. 浏览器手动验证（本地开发服务器）

先在**全新的** SQLite 上运行 `migrate` 与 `seed_demo`，随后按真实用户流程操作：

1. **alice 新建**：访问 `/post/new/`，填写标题 “Field notes from a first publish” 和三段正文，提交后跳转到 `/post/5/`，页面提示  
   `Your post has been published.`  
   数据库中出现 `owner=alice` 的新帖子。
2. **alice 编辑**：从详情页进入 `/post/5/edit/`，表单回填标题与正文；修改正文并保存后提示  
   `Your changes have been saved.`  
   详情页显示修改后的句子，作者仍是 alice。
3. **bob 越权编辑**：退出 alice，以 bob 登录，直接访问 `/post/5/edit/`。服务器返回 **HTTP 403**，页面标题为 “Author only · Project3”，提示  
   `Signed in as bob · no changes were made.`  
   页面未显示任何编辑表单字段。
4. **admin 后台新增**：退出 bob，进入 `/admin/` 以 admin 登录；在 Blog posts → Add blog post 新增 “A short note from the admin desk”，作者选 admin。保存后 Django admin 提示  
   `The blog post “A short note from the admin desk” was added successfully.`  
   列表同时显示 6 篇帖子的标题、作者与时间，并可按 owner 筛选。
5. **未登录访问**：清空 cookie 后打开 `/`，显示 **6 篇帖子**，顺序从新到旧；导航显示 Log in / Create account，不显示 Write。
6. **匿名访问表单**：自动化测试验证 `/post/new/` 与 `/post/<pk>/edit/` 的 GET/POST 均 302 到登录页，且不会产生或修改数据库记录。

最终本地演示库状态（`manage.py shell` 查询）：

```text
users 3 ['admin', 'alice', 'bob']
posts 6
6 | admin | A short note from the admin desk | 2026-12-27T05:25:46.548858+00:00
5 | alice | Field notes from a first publish | 2026-12-27T05:25:40.181639+00:00
4 | admin | A note on public reading        | 2026-12-26T05:25:21.749974+00:00
3 | bob   | Small habits for clearer writing | 2026-12-25T05:25:21.749974+00:00
2 | alice | Why a blog still matters         | 2026-12-24T05:25:21.749974+00:00
1 | admin | Welcome to Project3              | 2026-12-23T05:25:21.749974+00:00
```

其中 4 篇来自 `seed_demo`，第 5 篇由成员表单创建并编辑，第 6 篇由 admin 后台创建。原始截图位于 [figs/](figs/)，报告使用的裁切版本为 `*-fig.png`。

## 4. 报告截图复现命令

```powershell
# 仅在需要重置本地演示库时执行；会删除本地 db.sqlite3
Remove-Item .\db.sqlite3
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py seed_demo
.\.venv\Scripts\python.exe manage.py runserver
```

然后用浏览器按第 3 节的五个步骤操作。演示账号见根目录 [README.md](../README.md)。

## 5. 已知说明

- 自动测试为了让测试套件更快，使用 `MD5PasswordHasher` 覆盖测试环境；生产配置仍使用 Django 默认密码哈希器。
- `seed_demo` 只在账号首次创建时设置固定演示密码；已有账号保持原密码，也不会被提权。
- 报告截图使用 2026-12-27 的本地演示状态，因此比种子状态多出 2 篇帖子。
