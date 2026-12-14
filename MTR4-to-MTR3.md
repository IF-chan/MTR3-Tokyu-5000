# Tokyu 5000 系列：MTR4 → MTR3 车体与 LED 转换说明

本文记录本仓库样车的实际转换方法、测试反馈后的修正，以及仍存在的限制。它是当前实现的技术说明，不是所有 MTR4 资源包都适用的一键转换规范。

## 1. 来源、目标与目录安排

### 原始资源包

[[MTR4] Tokyu 5000 Series | 東急5000系 (1.0)](https://modrinth.com/resourcepack/mtr4-tokyu-5000-series-5000/version/1.0)

原作者：**NonPlayerCharacter**

### 目标环境

- Minecraft 1.20.1，资源包 `pack_format: 15`。
- MTR3：转换时核对的本地版本为 Yomi's MTR `1.20.1-3.6.7.2`；早期分析曾检查 `3.6.7.1`。
- LED 扩展：`MTR-ANTE 1.1.0+1.20.1`。
- 本实现不依赖 Metropolis 的 API。

检查依据包括本地 MTR/ANTE 源码以及实际安装 JAR 的类和字节码。源码与安装版本并不总一致，因此关键加载行为以实际 JAR 为准。

### 仓库文件布局

```text
MTR3-Tokyu-5000/
├─ [MTR3] Tokyu 5000 Series/       # 仅资源包内容
│  ├─ pack.mcmeta
│  ├─ pack.png
│  └─ assets/
│     ├─ mtr/
│     │  ├─ mtr_custom_resources.json
│     │  └─ tokyu_5000/
│     │     ├─ tokyu_5000.bbmodel
│     │     ├─ tokyu_5000.png
│     │     ├─ tokyu_5050.png
│     │     ├─ properties.json
│     │     └─ properties_5050_4car.json
│     └─ tokyu/scripts/
│        ├─ led.js
│        ├─ led_white.js
│        ├─ led_geometry.js
│        └─ minecraft_font.js
├─ scripts/build_body.py
├─ tests/validate_pack.py
├─ tests/LedSmokeTest.java
└─ MTR4-to-MTR3.md       # 转换说明
```

`build_body.py` 生成模型、贴图副本、车辆注册、部件属性、封面、包元数据及 LED 几何。`led.js`、`led_white.js`、`minecraft_font.js` 是手写脚本，重建不会覆盖它们。

## 2. 原包并不是一个完整车厢模型直接配一张贴图

原包包含：

- 1 个共用 Blockbench 模型；
- 5 套涂装贴图；
- 20 个单车定义：每种涂装分别有正向驾驶室车、普通中间车、受电弓中间车、反向驾驶室车；
- 20 个 `properties_*.json`；
- 20 个 `definition_*.json`。

其关系为：

```text
vehicles 条目
  ├─ modelResource                 几何部件
  ├─ textureResource               当前涂装
  ├─ modelPropertiesResource       部件用途、车门、灯光、显示屏
  └─ positionDefinitionsResource   部件实例位置与翻转布置
```

共用模型有 **366 个 cube、31 个分组**。窗口、门、车端等不是全部按整车位置摆好，而是依靠位置定义重复实例化。例如门段常见 Z 偏移为 `-120、-40、40、120`，车端使用 `±144`。

因此转换不仅要让 MTR3 能读取 `.bbmodel`，还要重建实例位置和首中尾筛选规则。

## 3. Blockbench 模型转换

### 3.1 合并 BB5 分组结构

原模型 `meta.format_version` 为 `5.0`，组名、原点等信息位于顶层 `groups`；`outliner` 节点主要保存 UUID 与 children。

为兼容旧版 MTR3 加载方式，脚本：

1. 用 `groups[].uuid` 建立查找表；
2. 按 `outliner` 节点 UUID 找到组定义；
3. 将组定义与递归展开的 children 合并；
4. 移除顶层 `groups`；
5. 将格式标记设为 `4.10`。

关键是**实际重建结构**，而不是只改版本字符串。当前目标分支也有 `BbModelCompat` 兼容处理，但资源包仍显式输出旧式分组结构。

### 3.2 保留 UV 基准和像素贴图

- 模型 UV 逻辑尺寸保持 **600 × 600**。
- 原始涂装 PNG 保持 **2400 × 2400**。
- 不把 UV 尺寸直接改为 PNG 像素尺寸，否则纹理坐标比例会改变。
- 共用模型只保留第一套内嵌纹理记录；游戏中的实际涂装由注册项的 `texture_id` 指定。
- 5050 验证车沿用同一几何与 UV，引用另一个外部 PNG。

### 3.3 缺面问题：`mirror_uv` 到 `shade` 的转换

游戏测试发现车端和车头侧面部分表面缺失。原模型相关零厚度 cube 使用了 `mirror_uv: true`。

实际检查本地 MTR3 的 `BbModelCompat.isMirrored` 后发现，它优先读取 `shade`，其次读取 `shading`，并将布尔值取反作为镜像标记，而不读取原模型的 `mirror_uv`。

当前转换写入：

```python
element['shade'] = not element.get('mirror_uv', False)
```

这不是调节光照的美术操作，而是在适配该加载器对字段的特殊解释。对于零厚度面，错误的镜像标记会影响贴图面和朝向，所以看起来可能像“缺贴图”，即使 PNG 文件实际存在。

### 3.4 高度修正

初版曾把 MTR4 的 `modelYOffset: 1.0` 转成所有 cube 的 `from/to/origin` 的 Y 坐标加 16。游戏截图显示车体相对原生转向架过高，因此撤销了这项额外偏移。

当前：

- 车体保留源模型坐标，不再额外加 1 方块；
- LED 几何同步撤销相同的 Y 偏移；
- 转向架继续使用 MTR3 原生模型和渲染基准。

这也说明 MTR4 的模型偏移字段不能不经基准核对就直接烘焙到 MTR3。

### 3.5 车长

按游戏测试反馈，将 MTR3 属性中的 `length` 从 20 改为 **19**。

此修改改变的是注册使用的车长规格，并未将源几何按 19/20 缩放。车长改变后，应重新选择车辆并生成列车，避免旧实例保留旧尺寸配置。

## 4. 部件、位置和编组转换

### 4.1 MTR4 部件转换到 MTR3 属性

主要映射：

| MTR4 | MTR3 | 说明 |
|---|---|---|
| `names[]` | `name` | 每个名字分别生成部件规则 |
| `renderStage` | `stage` | `LIGHT` 转为 `LIGHTS` |
| `condition: NORMAL` | `render_condition: ALL` | 普通部件 |
| `ON_ROUTE_FORWARDS` | `MOVING_FORWARDS` | 近似映射，状态语义并非完全相同 |
| `ON_ROUTE_BACKWARDS` | `MOVING_BACKWARDS` | 同上 |
| `DOORS_OPENED` | `DOORS_OPEN` | 开门指示灯等 |
| 位置定义引用 | `positions: [[x,z], ...]` | 解引用后直接写入 |
| `positionsFlipped` | `mirror: true` 的独立规则 | 不与普通布置混在一条规则中 |

本包使用到的位置定义 Y 均为 0，转换脚本对此有断言；不能将这一处理推广为自动支持任意 Y 偏移。

### 4.2 首尾车筛选不能只写白名单

MTR3 的筛选逻辑比较白名单和黑名单的匹配强度；单独写白名单不意味着其余车自动排除。

本实现使用：

- 首车：白名单 `1`，黑名单 `%1`；
- 尾车：白名单 `-1`，黑名单 `%1`；
- 第二节受电弓车：白名单 `2`，黑名单 `%1,1,-1`；
- 普通中间车：黑名单 `1,2,-1`。

精确车号匹配强于 `%1` 周期匹配，从而只在目标车位显示对应部件。

目前原 5000 样车属性含 **172 条部件规则**。三节测试编组为：

```text
首车 → 双受电弓中间车 → 尾车
```

这里的双受电弓来自原包 `pantograph_trailer` 的两条实例布置：未翻转 Z=-120，以及翻转 Z=+120。

## 5. 车门转换及站台侧修正

原包门扇通过 `doorZMultiplier` 的 `+10.9` 和 `-10.9` 区分滑动方向。

MTR3 使用：

- 整数 `door_max`：当前为 **11**；
- `door_offset`：选择 LEFT/RIGHT 信号和 POSITIVE/NEGATIVE 行程。

初版将未翻转半车绑定 LEFT、翻转半车绑定 RIGHT。用户游戏测试显示：站台侧可以上下车，非站台侧不能上下车，但门动画出现在相反一侧。这表明站台判定及乘降逻辑正常，错误位于可视模型的门信号绑定。

修正后的规则：

```python
side = 'LEFT' if flipped else 'RIGHT'
sign = '_POSITIVE' if doorZMultiplier > 0 else '_NEGATIVE'
door_offset = side + sign
```

`doorZMultiplier == 0` 的部件保持 `NONE`。

门扇本身的正负滑动方向未交换；只交换绑定的左右侧信号。没有改动游戏的站台判定、上下车权限或轨道数据。

## 6. 转向架、贯通道和声音

原包引用 MTR4 内置的转向架及 Eidan 贯通道资源，ZIP 中不包含这些资产。MTR3 不能原样解析这些路径。

当前方案：

- `base_train_type: k_train_small`，继承原生非 Jacobs 转向架；
- 使用 MTR3 原生 `ModelBogie`，不复制转向架几何；
- 转向架位置为 **±6.0 方块**，原包 ±6.5，此处保留样车近似；
- `gangway_connection_id: mtr:textures/entity/sp1900`；
- 行驶声 `k_train`，66 段；
- 门声 `sp1900`，关门声时间 0.5。

SP1900 贯通道与原包 Eidan 样式不同；这些是已知差异，不是声称已经完整还原的部分。

## 7. 为什么 LED 采用 ANTE 叠加渲染

原包文字并非写在贴图中，而是动态显示部件：

- `front_display`：车头目的地；
- `side_display`：车侧目的地；
- `run_number_display`：运行序号。

原始关键参数包括：

```json
{
  "displayType": "DESTINATION",
  "displayOptions": ["CYCLE_LANGUAGES"],
  "displayDefaultText": "回送",
  "displayMaxLineHeight": 1.5,
  "displayCjkSizeRatio": 2.0
}
```

运行编号原为 `DEPARTURE_INDEX`，三位补零，默认 `000`。MTR3 原生 `ROUTE_NUMBER` 是线路号，不等价于原发车序号，因此没有用它冒充。

根据验证需求，本实现不读取实际发车序号，始终显示 **000**。

MTR3 原生显示属性不足以直接表达原包的语言轮换、每屏默认文字和序号逻辑，因此车体保留原生渲染，LED 用 ANTE 叠加：

```json
"script_files": ["tokyu:scripts/led.js"]
```

注册项不设置 ANTE 的 `base_type`，以便 ANTE 包装已有车体 renderer，而不是替换成纯脚本车体。注意它与用于原生转向架继承的 `base_train_type` 是两个不同字段。

模型属性中删除原生 `display` 配置，避免原生文字与脚本文字叠加；屏幕几何和底板仍保留。

## 8. LED 几何定位

`led_geometry.js` 由构建脚本从源模型屏幕 cube 自动计算，不是手工估计位置。

步骤：

1. 找到三个显示屏分组中的平面元素；
2. 读取 `from`、`to`、`origin` 和 `rotation`；
3. 提取屏幕四角，并绕元素原点应用旋转；
4. 转换到 MTR3/ANTE 车厢局部坐标；
5. 应用实例翻转及 Z 偏移；
6. 沿面法线向外偏移 **0.0015 方块**，减少与底板重叠闪烁。

当前非翻转基础坐标映射为：

```text
X = -sourceX / 16
Y =  sourceY / 16
Z = -sourceZ / 16
```

随后再应用镜像和位置偏移。该映射结合了 MTR3 模型坐标转换与 Jon renderer/ANTE renderer 的旋转差异，不应直接套到其他渲染器上。

使用 ANTE 内置 `DisplayHelper`：

- 显式设置 `offsets: [[0,0,0]]`；
- `renderType: light`；
- 侧屏纹理 512×154；
- 首尾屏各 768×228，目的地区域 512×228，编号区域 256×192；
- 四角按外部观看的左上、左下、右下、右上排列。

首车屏绘制到 car index 0，尾车屏绘制到 `trainCars()-1`，双侧屏绘制到每节车。

## 9. LED 文字来源与生命周期

### 9.1 目的地

使用 ANTE `TrainWrapper`：

```javascript
train.isOnRoute()
train.getThisRoutePlatforms()
train.getThisRoutePlatformsNextIndex()
platform.destinationName
```

处理规则：

- 不在运营线路上：`回送`；
- 平台列表为空、目的地为空：`回送`；
- 末站 nextIndex 可能等于列表长度，夹紧到当前线路最后一条；
- 忽略 `||` 之后的元数据；
- 按 `|` 拆分语言，去除空白和重复项；
- 每 **4 秒**轮换语言；
- 不自动翻译，显示内容来自线路/站点实际提供的目的地数据。

### 9.2 生命周期和缓存

- `createTrain`：创建侧屏、首屏、尾屏三个显示实例；
- `renderTrain`：文字发生变化时才重绘及上传纹理，每次渲染仍提交各节显示模型；
- `disposeTrain`：关闭三张动态纹理，清理实例引用。

三个实例分别维护纹理，避免首尾编号区与侧屏区域混用。

## 10. Minecraft 像素字体转换

### 10.1 为什么不再用系统字体

初版使用 Java `SansSerif` 和 `Monospaced`，与 Minecraft 自身字形不同。根据测试反馈，改为直接读取游戏字体资源，以像素块绘制，不使用系统字体和轮廓抗锯齿。

`minecraft_font.js` 读取：

- `minecraft:font/include/default.json` 中的 bitmap 提供器；
- 提供器指定的字体图片，例如 `minecraft:textures/font/ascii.png`；
- `minecraft:font/unifont.zip` 中的 `.hex` 中日文字形。

资源通过 ANTE `Resources.readStream` / `Resources.readString` 在运行时加载。仓库不打包 Minecraft 自带字体图片或 Unihex 文件。

### 10.2 位图与 Unihex

- bitmap：按 provider 字符表分格，根据非透明像素提取字形；
- 字符表按 Unicode code point 处理，避免补充平面字符被错误拆成两个 UTF-16 单元导致越界；
- Unihex：解析每个字符的 16 行位图，转换为像素坐标；
- 应用代码中对应标准 1.20.1 的 CJK 宽度覆盖；
- 空格使用固定推进宽度；
- 缺失字符回退到 `?`；
- 字形缓存，避免每帧重新读取与解析资源。

该方案使用 Minecraft 字形数据，但不是调用 Minecraft Font renderer，因此不承诺支持所有自定义字体 provider。尤其 TTF provider 不在当前支持范围内。

### 10.3 字号过大与垂直偏上的修正

测试截图显示“回送”过大且偏上。原因包括：

1. 早期按屏幕剩余空间尽量放大文字，没有落实原包行高限制；
2. 按名义行高/基线居中，但 bitmap 与 Unihex 的 top 值和实际点亮区域不同。

当前 `mcTextLayout` 统计整串文字的实际像素边界：

```text
minX / maxX：计入各字符 advance 后的可见横向边界
minY / maxY：计入字形 top 后的可见纵向边界
```

再用可见边界计算缩放和中心，而不是按固定基线放置。

原包 `displayMaxLineHeight=1.5` 映射为可见字形高度上限：

| 屏幕 | 原模型平面高度 | 当前字形上限 |
|---|---:|---:|
| 车头目的地 | 4 模型单位 | 屏高的 37.5% |
| 侧面目的地 | 3 模型单位 | 屏高的 50% |
| 运行编号 | 3 模型单位 | 屏高的 50% |

缩放使用偶数整数，兼顾 8px Latin 与 16px Unihex 字形的像素对齐。极长文字达到最小缩放后会被裁切。

这是本移植对原包行高的显式映射，**不是已经验证与 MTR4 原渲染器逐像素一致**。原包 `displayCjkSizeRatio=2.0` 也没有作为独立比例完整复刻。

## 11. 新增 5050 四节验证车

原 5000 验证条目不变。新增：

- ID：`tokyu_5050_4car_test`；
- 选择器名称：`Tokyu 5050 Series (4-car Test / Single Pantograph A+B)`；
- 整列使用原包普通 5050 涂装；
- 属性文件：`properties_5050_4car.json`；
- LED 入口：`led_white.js`。

四节编组：

```text
首车 → 单弓 A → 单弓 B → 尾车
```

- 第二节 A：保留未翻转 Z=-120 的一个受电弓；
- 第三节 B：保留翻转 Z=+120 的一个受电弓；
- A/B 是同一受电弓模型的两种位置/朝向配置，不是两种不同机械结构；
- 每个中间车只有一个受电弓。

`led_white.js` 包含原 `led.js` 后将颜色改为 `0xFFFFFF`。白色适用于所有目的地屏及 `000` 编号；原 5000 条目仍保持 `0xFF9900` 橙色。

资源包没有自动锁定编组长度，需要用户在游戏中手动选择 **4 节**。

## 12. 重建与测试

在仓库根目录执行：

```powershell
python scripts/build_body.py 'D:\Game\KivotosRailway_1.20.1\资源包\#日本\Tokyu_5000_5050_5080_Series_V1.0.zip'
python tests/validate_pack.py
java --class-path '路径\MTR-ANTE-1.1.0+1.20.1.jar' tests/LedSmokeTest.java '[MTR3] Tokyu 5000 Series' '路径\Minecraft客户端.jar' '路径\assets'
```

### 结构测试

当前 7 项测试覆盖：

- 模型元素、UV 尺寸、分组引用；
- `mirror_uv` 与转换镜像标记；
- 车长 19；
- 首中尾筛选与受电弓车位；
- 四节 A/B 各单弓的数量、位置和镜像；
- 门扇左右侧信号绑定；
- 资源引用、屏幕朝外法线和 LED 固定编号策略。

这些是静态配置检查，不会模拟真实站台或实际车门画面。

### LED 脚本测试

`LedSmokeTest.java` 使用 ANTE JAR 自带 Rhino 执行实际 JS，并读取本地 Minecraft 字形资源；列车上下文和 GPU 提交使用模拟对象。

覆盖：

- 数字 bitmap 和中文 Unihex 字形读取；
- 无服务、空列表、空文本、末站索引；
- 多语言拆分；
- 中文、日文、英文和 `000` 的可见高度与垂直中心；
- 纹理上传缓存、生命周期释放；
- 白色颜色覆盖及四节车绘制数量。

测试夹具中的 Unihex 文件哈希针对本地 1.20.1 assets；正式脚本通过资源管理器读文件，不依赖该磁盘哈希。

最近一次四节验证车构建后，结构和 Rhino 测试均通过。**测试通过不等于游戏内渲染已经验收。**

## 13. 尚需游戏验证与已知限制

- 左右站台、折返前后门扇是否与可乘降侧一致（已验证通过）
- 受电弓高度、位置、朝向和接触网视觉关系（已验证通过）
- 车头、车端零厚度面是否完整（已验证通过）
- 字体在不同资源包组合下的读取与排版
- 屏幕遮挡、发光、透明材质和着色器兼容性
- 停站、折返、入库时头尾灯状态（已验证通过）
- MTR3 cube 尺寸取整可能产生的小数几何差异
- 转向架 ±6.0 与原包 ±6.5 的差异
- 贯通道使用 SP1900 替代样式
- 门行程 11 与原包 10.9 的差异

修改后应替换游戏中的旧资源包并重新加载。涉及车长或编组时，建议重新选择车型并生成列车，而不只观察已有实例。
