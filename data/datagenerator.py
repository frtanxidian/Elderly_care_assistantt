import pandas as pd
import random

def generate_data(rows=96):
    data = []
    for i in range(rows):
        is_anomaly = random.random() < 0.05  # 5% 异常概率
        
        if is_anomaly:
            hr = random.randint(110, 150)
            spo2 = random.randint(88, 94)
            bp = f"{random.randint(145, 160)} / {random.randint(95, 105)}"
            glucose = round(random.uniform(8.0, 12.0), 1)
        else:
            hr = random.randint(60, 90)
            spo2 = random.randint(95, 100)
            bp = f"{random.randint(110, 135)} / {random.randint(70, 85)}"
            glucose = round(random.uniform(4.0, 6.5), 1)
            
        steps = 1475 + (i * random.randint(50, 150)) # 步数累加
        data.append([hr, spo2, bp, glucose, steps])
    
    return data

# 初始的4组数据
initial_data = [
    [62, 97, "118 / 76", 5.3, 568],
    [70, 98, "126 / 82", 8.5, 896],
    [130, 97, "124 / 80", 6.0, 1367],
    [75, 98, "130 / 84", 5.9, 1475]
]

# 生成余下的96组
new_data = generate_data(96)
all_data = initial_data + new_data

df = pd.DataFrame(all_data, columns=[
    "Heart Rate (bpm)", 
    "Blood Oxygen Saturation (%)", 
    "Blood Pressure (mmHg)", 
    "Blood Glucose (mmol/L)", 
    "Steps"
])

df.to_csv("elderly_health_data.csv", index=False)
print("成功生成 100 组数据并保存为 elderly_health_data.csv")