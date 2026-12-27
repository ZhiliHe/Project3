# Project3 实验报告（XeLaTeX）

本目录是可直接上传到 Overleaf 的深圳大学实验报告工程。

正文严格采用模板的五节一级结构，顺序为
**Objectives → Overview → Implementations → Results → Discussion**，不添加额外的
二级章节；五节之外仅保留模板自带的封面页与教师批阅页。

## 文件

| 文件 | 说明 |
|---|---|
| `main.tex` | 报告源码，文件头已声明 `% !TeX program = xelatex` |
| `main.pdf` | 本地编译产物，共 7 页：封面 1 页、**正文 5 页**、教师批阅页 1 页 |
| `figs/architecture.png` | 系统结构与权限路径图 |
| `figs/home.png` | 公共首页（未登录）截图 |
| `figs/create-fig.png`、`figs/edit-fig.png` | 新建、编辑表单截图（报告用裁切版） |
| `figs/denied-fig.png`、`figs/admin-fig.png` | 越权 403、admin 新增成功截图（报告用裁切版） |
| `figs/*.png` 其余文件 | 原始截图与报告图片的未裁切版本 |
| `test-output.txt` | `python manage.py test -v 2` 的完整输出（43 项通过） |
| `verification.md` | 环境、命令、浏览器操作与最终数据库状态的验证记录 |

## 在 Overleaf 中编译

1. 将 `report_overleaf.zip` 上传到 Overleaf（New Project → Upload Project），或在 Overleaf 中新建项目后上传本目录内容。
2. 在 **Menu → Compiler** 选择 **XeLaTeX**（源码第一行也带有 `% !TeX program = xelatex`）。
3. 主文档设为 `main.tex`，点击 Recompile。

模板会自动优先使用 Overleaf 自带的 **Noto Serif CJK SC**；本地若没有该字体则回退到 Fandol，因此两种环境下都能编译。正文在本地编译结果中恰好为 5 页（PDF 第 2–6 页），第 7 页是模板的教师批阅页。正文只使用模板的五个一级章节，修改文字后请留意总页数不要超过 5 页。

## 图表来源

- 图 1：根据 `blogs/views.py`、`blogs/forms.py`、`blogs/models.py` 的最终实现绘制的结构/权限图。
- 图 2：`home.png` 原图为 1440×1000，由本地运行中的页面在未登录状态下截取。
- 图 3：`create-fig.png`、`edit-fig.png` 为 `create.png`、`edit.png` 去掉底部空白后的报告版；操作者为 alice，表单填写与保存均在浏览器中实际完成。
- 图 4：`denied-fig.png`、`admin-fig.png` 为 `denied.png`、`admin.png` 的裁切版；bob 访问 alice 帖子的编辑 URL 得到 403，admin 在后台新增帖子后列表顶部显示成功提示。

截图日期：2026-12-27（Asia/Shanghai）。截图中的 6 篇帖子 = `seed_demo` 的 4 篇 + alice 通过成员表单新增的 1 篇 + admin 通过 admin 新增的 1 篇。

## 本地编译命令

本机没有 TeX Live 时，可使用 Tectonic 0.17.0（XeTeX 引擎）：

```powershell
tectonic --keep-logs -o . main.tex
```

本仓库的 PDF 由 Tectonic 0.17.0 编译生成；在 Overleaf 中请使用 XeLaTeX 编译器。验证信息见 [verification.md](verification.md)。
