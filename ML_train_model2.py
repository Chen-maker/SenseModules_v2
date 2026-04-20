import numpy as np
from tensorflow.keras.callbacks import EarlyStopping
import matplotlib.pyplot as plt
import tensorflow as tf
from ML_data_loader import load_data  # 假设data_load.py在同目录下
from ML_model_builder_test import build_model  # 假设ML_model_builder.py在同目录下

# 实时绘制准确率的回调函数
class PlotLearning(tf.keras.callbacks.Callback):
    def on_train_begin(self, logs={}):
        self.epochs = []
        self.accuracy = []
        self.val_accuracy = []
        plt.ion()  # 开启实时绘图模式

    def on_epoch_end(self, epoch, logs={}):
        # 记录每个 epoch 的训练和验证准确率
        self.epochs.append(epoch)
        self.accuracy.append(logs.get('accuracy'))
        self.val_accuracy.append(logs.get('val_accuracy'))

        # 清除前一张图并绘制新的图
        plt.clf()
        plt.plot(self.epochs, self.accuracy, label='Training Accuracy')
        plt.plot(self.epochs, self.val_accuracy, label='Validation Accuracy')
        plt.xlabel('Epochs')
        plt.ylabel('Accuracy')
        plt.title('Real-time Accuracy vs Epochs')
        plt.legend()
        plt.pause(0.1)  # 暂停以更新图像

# 保存并展示训练历史的函数
def plot_final_history(history, save_path="training_history.png"):
    # 提取训练和验证的准确率及损失
    train_accuracy = history.history['accuracy']
    val_accuracy = history.history['val_accuracy']
    train_loss = history.history['loss']
    val_loss = history.history['val_loss']
    
    # 创建图形，包含两个子图
    plt.figure(figsize=(12, 5))

    # 绘制准确率曲线
    plt.subplot(1, 2, 1)
    plt.plot(train_accuracy, label='Training Accuracy')
    plt.plot(val_accuracy, label='Validation Accuracy')
    plt.xlabel('Epochs')
    plt.ylabel('Accuracy')
    plt.title('Accuracy vs Epochs')
    plt.legend()

    # 绘制损失曲线
    plt.subplot(1, 2, 2)
    plt.plot(train_loss, label='Training Loss')
    plt.plot(val_loss, label='Validation Loss')
    plt.xlabel('Epochs')
    plt.ylabel('Loss')
    plt.title('Loss vs Epochs')
    plt.legend()

    # 保存图像
    plt.tight_layout()
    plt.savefig(save_path)
    plt.show()

# 主函数
def main():
    # 数据目录
    base_directory = r'D:\Code\bachelor\SenseModules_v2\methode2\raw_human_activities'
    
    # 加载数据
    dataset, labels = load_data(base_directory)

    # 将数据集分成前1/3、中1/3和后1/3，并从每部分抽取后20%的数据构建验证集
    n_samples = len(dataset)
    section_size = n_samples // 3
    val_split_ratio = 0.2 / 3  # 每部分抽取的比例，使得最终验证集约为20%
    train_indices, val_indices = [], []

    for i in range(3):
        start_idx = i * section_size
        end_idx = (i + 1) * section_size
        indices = np.arange(start_idx, end_idx)
        
        # 按顺序抽取最后的部分数据作为验证集
        val_size = int(section_size * val_split_ratio)
        val_indices_part = indices[-val_size:]  # 后 val_size 个作为验证集
        
        # 剩余数据作为训练集
        train_indices_part = indices[:-val_size]
        
        # 添加到总的训练和验证索引列表中
        train_indices.extend(train_indices_part)
        val_indices.extend(val_indices_part)

    # 根据索引划分数据集和标签
    train_data = dataset[train_indices]
    train_labels = labels[train_indices]
    val_data = dataset[val_indices]
    val_labels = labels[val_indices]
    
    # 构建模型
    model = build_model(input_shape=(60, 640, 2), num_classes=3)

    # 编译模型
    model.compile(optimizer='adam', loss='sparse_categorical_crossentropy', metrics=['accuracy'])

    # 实例化早停和绘图回调
    early_stopping = EarlyStopping(monitor='val_loss', patience=50, restore_best_weights=True)
    plot_learning = PlotLearning()

    # 模型训练
    history = model.fit(
        train_data, train_labels,
        epochs=50,
        batch_size=32,
        validation_data=(val_data, val_labels),
        callbacks=[early_stopping, plot_learning]  # 添加早停和实时绘图回调
    )

    # 打印最终的训练和验证准确率
    print("Final Training Accuracy: {:.2f}%".format(history.history['accuracy'][-1] * 100))
    print("Final Validation Accuracy: {:.2f}%".format(history.history['val_accuracy'][-1] * 100))

    # 绘制并保存最终的准确率和损失曲线图
    plot_final_history(history, save_path="final_training_history.png")

    # 模型评估
    loss, accuracy = model.evaluate(val_data, val_labels)
    print("Validation Loss: {:.4f}".format(loss))
    print("Validation Accuracy: {:.2f}%".format(accuracy * 100))

if __name__ == "__main__":
    main()
