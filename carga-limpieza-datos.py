# Importar librerías necesarias
import pandas as pd 

# visualizar el contenido del archivo CSV
ruta_csv = r"c:\\Users\\Augus\\Trabajos de SIC\\kairoz-planificador-de-estudio-con-medici-n-de-rendimiento\\Exam_Score_Prediction.csv"
df =  pd.read_csv(ruta_csv) # conversion del archivo CSV a un DataFrame de pandas

print(df.shape)
print(df.columns)
print(df.head())  
