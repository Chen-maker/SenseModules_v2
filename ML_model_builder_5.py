import tensorflow as tf
layers = tf.keras.layers
models = tf.keras.models

def build_3d_cnn_lstm_model(input_shape=(640, 640, 2), num_classes=5):
    """
    构建基于论文的 3D-CNN+LSTM 模型
    :param input_shape: 输入数据的形状 (时间步数, 特征宽度, 特征高度, 通道数)
    :param num_classes: 分类类别数量
    :return: 构建的模型
    """
    # 输入层
    input_layer = layers.Input(shape=input_shape)

    # 3D 卷积块 1
    x = layers.Conv3D(filters=16, kernel_size=(3, 3, 3), activation='relu', padding='same')(input_layer)
    x = layers.BatchNormalization()(x)
    x = layers.MaxPooling3D(pool_size=(2, 2, 2))(x)
    x = layers.Dropout(0.3)(x)

    # 3D 卷积块 2
    x = layers.Conv3D(filters=32, kernel_size=(3, 3, 3), activation='relu', padding='same')(x)
    x = layers.BatchNormalization()(x)
    x = layers.MaxPooling3D(pool_size=(2, 2, 2))(x)
    x = layers.Dropout(0.3)(x)

    # 3D 卷积块 3
    x = layers.Conv3D(filters=64, kernel_size=(3, 3, 3), activation='relu', padding='same')(x)
    x = layers.BatchNormalization()(x)
    x = layers.MaxPooling3D(pool_size=(2, 2, 2))(x)
    x = layers.Dropout(0.4)(x)

    # Flatten 层将 3D 特征转换为 2D 格式
    x = layers.Reshape((x.shape[1], -1))(x)

    # LSTM 层
    x = layers.LSTM(units=128, return_sequences=False)(x)
    x = layers.Dropout(0.4)(x)

    # 全连接层
    x = layers.Dense(units=128, activation='relu')(x)
    x = layers.Dropout(0.5)(x)

    # 输出层
    output_layer = layers.Dense(units=num_classes, activation='softmax')(x)

    # 构建模型
    model = models.Model(inputs=input_layer, outputs=output_layer)
    return model

# 创建模型
model = build_3d_cnn_lstm_model(input_shape=(640, 640, 2), num_classes=3)

# 编译模型
model.compile(
    optimizer=tf.keras.optimizers.Adam(learning_rate=1e-4),
    loss='sparse_categorical_crossentropy',
    metrics=['accuracy']
)

# 查看模型结构
model.summary()