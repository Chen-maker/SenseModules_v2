import tensorflow as tf
layers = tf.keras.layers
models = tf.keras.models

def build_model(input_shape=(60, 640, 2), num_classes=2):
    input_layer = layers.Input(shape=input_shape)
    doppler_input = layers.Lambda(lambda x: x[..., 0:1])(input_layer)
    micro_doppler_input = layers.Lambda(lambda x: x[..., 1:2])(input_layer)

    # Doppler Profile 分支
    doppler_branch = layers.Conv2D(32, (3, 3), activation='relu', padding='same', kernel_regularizer=tf.keras.regularizers.l2(0.01))(doppler_input)
    doppler_branch = layers.MaxPooling2D((2, 2))(doppler_branch)
    doppler_branch = layers.Conv2D(64, (3, 3), activation='relu', padding='same', kernel_regularizer=tf.keras.regularizers.l2(0.01))(doppler_branch)
    doppler_branch = layers.MaxPooling2D((2, 2))(doppler_branch)
    doppler_branch = layers.Reshape((-1, doppler_branch.shape[-1]))(doppler_branch)  # 调整形状以适应 LSTM
    doppler_branch = layers.LSTM(64, return_sequences=False)(doppler_branch)  # 加入 LSTM 层

    # Micro Doppler Signature 分支
    micro_doppler_branch = layers.Conv2D(32, (3, 3), activation='relu', padding='same', kernel_regularizer=tf.keras.regularizers.l2(0.01))(micro_doppler_input)
    micro_doppler_branch = layers.MaxPooling2D((2, 2))(micro_doppler_branch)
    micro_doppler_branch = layers.Conv2D(64, (3, 3), activation='relu', padding='same', kernel_regularizer=tf.keras.regularizers.l2(0.01))(micro_doppler_branch)
    micro_doppler_branch = layers.MaxPooling2D((2, 2))(micro_doppler_branch)
    micro_doppler_branch = layers.Reshape((-1, micro_doppler_branch.shape[-1]))(micro_doppler_branch)  # 调整形状
    micro_doppler_branch = layers.LSTM(64, return_sequences=False)(micro_doppler_branch)  # 加入 LSTM 层

    # 特征融合层
    merged = layers.concatenate([doppler_branch, micro_doppler_branch])
    dense = layers.Dense(64, activation='relu', kernel_regularizer=tf.keras.regularizers.l2(0.01))(merged)
    dense = layers.Dropout(0.6)(dense)
    output_layer = layers.Dense(num_classes, activation='softmax')(dense)

    model = models.Model(inputs=input_layer, outputs=output_layer)
    return model

# 创建并编译模型
model = build_model()
model.compile(optimizer='adam', loss='sparse_categorical_crossentropy', metrics=['accuracy'])
model.summary()
