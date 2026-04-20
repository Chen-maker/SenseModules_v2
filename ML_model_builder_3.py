import tensorflow as tf
layers = tf.keras.layers
models = tf.keras.models

def build_model(input_shape=(60, 640, 2), num_classes=3):
    # 输入层，接受 (60, 640, 2) 的输入
    input_layer = layers.Input(shape=input_shape)
    
    # 第一卷积块
    x = layers.Conv2D(16, (3, 3), activation='relu', padding='same', kernel_regularizer=tf.keras.regularizers.l2(0.0005))(input_layer)
    x = layers.BatchNormalization()(x)  # 批量归一化
    x = layers.MaxPooling2D((2, 2))(x)
    x = layers.Dropout(0.3)(x)
    
    # 第二卷积块
    x = layers.Conv2D(32, (3, 3), activation='relu', padding='same', kernel_regularizer=tf.keras.regularizers.l2(0.0005))(x)
    x = layers.BatchNormalization()(x)
    x = layers.MaxPooling2D((2, 2))(x)
    x = layers.Dropout(0.3)(x)

    # 第三卷积块
    x = layers.Conv2D(64, (3, 3), activation='relu', padding='same', kernel_regularizer=tf.keras.regularizers.l2(0.0005))(x)
    x = layers.BatchNormalization()(x)
    x = layers.MaxPooling2D((2, 2))(x)
    x = layers.Dropout(0.4)(x)

    # 展平层
    x = layers.Flatten()(x)

    # 全连接层
    x = layers.Dense(128, activation='relu', kernel_regularizer=tf.keras.regularizers.l2(0.0005))(x)
    x = layers.Dropout(0.4)(x)
    
    # 输出层
    output_layer = layers.Dense(num_classes, activation='softmax')(x)

    # 构建模型
    model = models.Model(inputs=input_layer, outputs=output_layer)
    return model

# 创建并编译模型
model = build_model()
model.compile(optimizer=tf.keras.optimizers.Adam(learning_rate=1e-5), loss='sparse_categorical_crossentropy', metrics=['accuracy'])

# 输出模型结构摘要
model.summary()
