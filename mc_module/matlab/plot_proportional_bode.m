function plot_proportional_bode(K)
%PLOT_PROPORTIONAL_BODE 绘制比例环节 G(s) = K 的伯德图（含逐行中文注释）
%
% 一、功能
%   绘制比例环节 G(s) = K 的伯德图，分上下两幅：
%     上图：幅频特性，是一条水平线，高度为 20*log10(|K|) dB
%     下图：相频特性，是一条水平线，K>0 时为 0°，K<0 时为 180°
%
% 二、运行方法
%   1) 在 MATLAB 中把“当前文件夹”切换到本文件所在目录：
%        motor_control/mc_module/matlab
%   2) 在命令行窗口输入下面任意一条，然后按回车：
%        plot_proportional_bode        % 使用默认 K = 10
%        plot_proportional_bode(0.5)   % 指定 K = 0.5
%   3) 也可以直接打开本文件，点击编辑器上方的“运行”按钮
%
% 三、比例环节的频率特性（与频率无关）
%   幅频特性  L(w) = 20*log10(|K|)   [dB]
%   相频特性  phi(w) = 0            [°]（K > 0）
%             phi(w) = 180          [°]（K < 0）
%
% 四、MATLAB 基础语法提示（给不熟悉 MATLAB 的读者）
%   %         注释符号，从 % 到行尾的内容都不执行
%   ...       续行符，表示下一行仍然属于同一条语句
%   ;         语句末尾加分号：执行但不打印结果；不加分号会打印结果
%   =         赋值；判断相等要用 ==
%   []        方括号创建数组，如 [0 0.447 0.741] 是一个 1×3 数组
%   ()        圆括号用于调用函数或取数组元素，如 w(1) 取 w 的第 1 个元素
%   '...'     单引号括起来的是字符/字符串，如 'LineWidth'
%   %...%     以 %% 开头的行是一个“节”，可以点击“运行节”只执行这一段
%   function ... end   定义函数，文件名必须和函数名一致
%
% 五、说明
%   本脚本直接按定义计算并绘图，结果与 bode(tf(K, 1)) 一致，
%   这样更容易看出“幅值为常数、相位为常数”这一比例环节特征。

%% 1. 参数检查：没有传入 K 时使用默认值 10
if nargin < 1 || isempty(K)
    % nargin：调用函数时实际传入的参数个数，< 1 表示一个参数都没传
    % isempty(K)：K 是否为空，例如调用 plot_proportional_bode([])
    % ||：逻辑“或”
    K = 10;   % 默认比例系数，可自行修改
end

% validateattributes：检查 K 是否合法
%   必须为：数值型(numeric)、标量(scalar)、实数(real)、
%           有限值(finite)、不等于零(nonzero)
%   若 K = 0，则 20*log10(0) = -Inf，无法正常绘图，所以不允许
% 参数依次为：被检查的变量、允许的类型、必须满足的属性、
%             函数名、变量名、该变量是第几个参数
validateattributes(K, {'numeric'}, {'scalar', 'real', 'finite', 'nonzero'}, ...
    mfilename, 'K', 1);   % mfilename 自动取当前文件名，用于报错提示

%% 2. 计算频率特性和绘图数据
% logspace(a, b, n)：生成 n 个按对数等间隔分布的数，范围从 10^a 到 10^b
% 这里生成 500 个点，范围 10^-2 ~ 10^4，即 0.01 ~ 10000 rad/s
w = logspace(-2, 4, 500);

% 20*log10(abs(K))：伯德图幅值公式，单位 dB
% log10 是以 10 为底的对数；abs(K) 取绝对值，保证幅值为正
magDb = 20*log10(abs(K));

% angle(K)：复数 K 的相角，单位是弧度；乘 180/pi 换算成角度
% K > 0 时 angle 返回 0；K < 0 时返回 pi，即 180°
phaseDeg = angle(K)*180/pi;

% 比例环节的幅值和相位不随频率变化，所以把常数复制成与 w 等长的数组
% ones(size(w))：生成一个与 w 同样大小的、元素全为 1 的数组
magLine = magDb * ones(size(w));
phaseLine = phaseDeg * ones(size(w));

%% 3. 创建图形窗口
% figure：新建一个图形窗口
% 'Name' 和后面的值组成“名称-值”参数对，用来设置窗口标题
% 'NumberTitle','off'：不显示默认的“Figure 1”编号
% 'Color','w'：背景设为白色（w 是 white 的缩写）
fig = figure('Name', '比例环节伯德图', 'NumberTitle', 'off', 'Color', 'w');

% set：设置对象属性
% 'Position' 是窗口位置和大小，格式为 [左 下 宽 高]，单位是像素
set(fig, 'Position', [200 150 760 600]);

%% 4. 绘制幅频特性（上半部分）
% subplot(2,1,1)：把图窗分成 2 行 1 列，并选中第 1 个子图
% ax1 是这个子图的“坐标轴对象”，后面操作都用它指定画在哪里
ax1 = subplot(2, 1, 1);

% semilogx：横轴为对数刻度的折线图（伯德图的横轴就是对数频率轴）
% 第一个参数 ax1 指定画在哪个坐标轴上
% 'LineWidth',2：线宽为 2 磅
% 'Color',[...]：RGB 颜色，三个分量取值 0~1，这里是蓝色
semilogx(ax1, w, magLine, 'LineWidth', 2, 'Color', [0 0.447 0.741]);

grid(ax1, 'on');      % 打开主网格
grid(ax1, 'minor');   % 打开次网格，对数轴上会显示更细的网格线

% xlim：设置横轴范围，w(1) 是第一个频率点，w(end) 是最后一个
xlim(ax1, [w(1), w(end)]);

% ylim：设置纵轴范围，以幅值线为中心上下各留 12 dB 的空白
ylim(ax1, [magDb - 12, magDb + 12]);

ylabel(ax1, '幅值 (dB)');   % 设置纵轴标签

% sprintf：按格式生成字符串
% %g 表示以尽量紧凑的形式显示数字，这里把 K 的值填进字符串
title(ax1, sprintf('比例环节 G(s) = %g 的伯德图', K));

% text：在图中添加文字
% 前两个数字 0.04、0.85 是文字的位置
% 'Units','normalized'：位置使用相对坐标，范围 0~1，
%                        (0,0) 是左下角，(1,1) 是右上角
% 'BackgroundColor','w'：文字背景设为白色，避免压住曲线
% %+.2f：带正负号、保留 2 位小数
text(ax1, 0.04, 0.85, sprintf('20lg|K| = %+.2f dB', magDb), ...
    'Units', 'normalized', 'FontSize', 10, 'BackgroundColor', 'w');

%% 5. 绘制相频特性（下半部分）
ax2 = subplot(2, 1, 2);

semilogx(ax2, w, phaseLine, 'LineWidth', 2, 'Color', [0.850 0.325 0.098]);

% hold on：保持当前图形，让后面的绘图叠加在上面，而不是把它覆盖掉
hold(ax2, 'on');

% yline：画一条水平参考线，这里画在 y = 0 处
% '--' 表示虚线；'LineWidth',1 表示线宽为 1 磅
yline(ax2, 0, '--', 'Color', [0.5 0.5 0.5], 'LineWidth', 1);

grid(ax2, 'on');
grid(ax2, 'minor');
xlim(ax2, [w(1), w(end)]);

% 相位范围固定为 -200° ~ 200°，这样 0° 和 180° 都能清楚显示
ylim(ax2, [-200, 200]);

% yticks：手动指定纵轴刻度的位置
% -180:90:180 是“冒号表达式”：从 -180 开始、步长 90、到 180 结束
yticks(ax2, -180:90:180);

ylabel(ax2, '相位 (°)');

% xlabel 字符串里的 \omega 是 TeX 语法，会显示成希腊字母 ω
xlabel(ax2, '频率 \omega (rad/s)');

% 在 sprintf 中要写成 \\phi（两个反斜杠），
% 输出后的 \phi 再由 text 解释为希腊字母 φ
% ^{\\circ} 表示上标圆圈，即度数符号 °
text(ax2, 0.04, 0.80, sprintf('\\phi = %g^{\\circ}', phaseDeg), ...
    'Units', 'normalized', 'FontSize', 10, 'BackgroundColor', 'w');

%% 6. 保存图片（可选）
% 取消下面一行开头的 % 号，即可把当前图窗保存为 PNG 图片
% exportgraphics：把图窗导出为图片文件
% 'Resolution',200：图片分辨率为 200 dpi
% exportgraphics(fig, 'proportional_bode.png', 'Resolution', 200);

end   % 函数结束，与第 1 行的 function 配对
