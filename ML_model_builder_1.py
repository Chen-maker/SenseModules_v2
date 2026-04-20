import tensorflow as tf
from tensorflow.keras.callbacks import EarlyStopping

# 设置别名以便更简洁地调用
layers = tf.keras.layers
models = tf.keras.models

def build_model(input_shape=(60, 640, 2), num_classes=2):
    # 定义输入层
    input_layer = layers.Input(shape=input_shape)

    # 将输入拆分为两个特征通道
    doppler_input = layers.Lambda(lambda x: x[..., 0:1])(input_layer)
    micro_doppler_input = layers.Lambda(lambda x: x[..., 1:2])(input_layer)

    # Doppler Profile 分支
    doppler_branch = layers.Conv2D(32, (3, 3), activation='relu', padding='same', kernel_regularizer=tf.keras.regularizers.l2(0.0005))(doppler_input)
    doppler_branch = layers.MaxPooling2D((2, 2))(doppler_branch)
    doppler_branch = layers.Dropout(0.3)(doppler_branch)
    doppler_branch = layers.Conv2D(64, (3, 3), activation='relu', padding='same', kernel_regularizer=tf.keras.regularizers.l2(0.0005))(doppler_branch)
    doppler_branch = layers.MaxPooling2D((2, 2))(doppler_branch)
    doppler_branch = layers.Dropout(0.3)(doppler_branch)
    doppler_branch = layers.Flatten()(doppler_branch)

    # Micro Doppler Signature 分支
    micro_doppler_branch = layers.Conv2D(32, (3, 3), activation='relu', padding='same', kernel_regularizer=tf.keras.regularizers.l2(0.0005))(micro_doppler_input)
    micro_doppler_branch = layers.MaxPooling2D((2, 2))(micro_doppler_branch)
    micro_doppler_branch = layers.Dropout(0.3)(micro_doppler_branch)
    micro_doppler_branch = layers.Conv2D(64, (3, 3), activation='relu', padding='same', kernel_regularizer=tf.keras.regularizers.l2(0.0005))(micro_doppler_branch)
    micro_doppler_branch = layers.MaxPooling2D((2, 2))(micro_doppler_branch)
    micro_doppler_branch = layers.Dropout(0.3)(micro_doppler_branch)
    micro_doppler_branch = layers.Flatten()(micro_doppler_branch)

    # 特征融合层：将两个分支的输出拼接在一起
    merged = layers.concatenate([doppler_branch, micro_doppler_branch])

    # 全连接层
    dense = layers.Dense(64, activation='relu', kernel_regularizer=tf.keras.regularizers.l2(0.0005))(merged)
    dense = layers.Dropout(0.4)(dense)  # 增加 Dropout 防止过拟合
    output_layer = layers.Dense(num_classes, activation='softmax')(dense)

    # 构建模型
    model = models.Model(inputs=input_layer, outputs=output_layer)
    return model

# 创建模型
model = build_model()

# 编译模型，设置更低的学习率和适合多分类的损失函数
model.compile(optimizer=tf.keras.optimizers.Adam(learning_rate=1e-5), loss='sparse_categorical_crossentropy', metrics=['accuracy'])

# 输出模型结构摘要
model.summary()

# 定义 EarlyStopping 回调，监控验证损失并在 5 个 epoch 后停止训练
early_stopping = EarlyStopping(monitor='val_loss', patience=5, restore_best_weights=True)
