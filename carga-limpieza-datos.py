# Importar librerías necesarias
import pandas as pd 

# visualizar el contenido del archivo CSV
ruta_csv = r"c:\\Users\\Augus\\Trabajos de SIC\\kairoz-planificador-de-estudio-con-medici-n-de-rendimiento\\Exam_Score_Prediction.csv"
df =  pd.read_csv(ruta_csv) # conversion del archivo CSV a un DataFrame de pandas

print(df.shape)
print(df.columns)
print(df.head())  

#  Se analizaran los tipos de datos de cada columna para determinar si es necesario realizar alguna limpieza de datos.
print(df.dtypes)

print(df["class_attendance"]) # Visulizacion de la columna "class_attendance " para determinar si es necesario realizar alguna limpieza de datos.


# Analisis de NaN en el archivo de datos.
print(df.isnull().sum())

colu = ["gender", "course", "internet_access", "sleep_quality", "study_method", "facility_rating", "exam_difficulty"]
for col in colu:
    print("========= col =========")
    print("Nulos nativos", df[col].isnull().sum())

# Eliminar espacios al incio y final en texto para detectar vacios  o espacios ocultos
    limpio = df[col].astype(str).str.strip()
    vacios_espacios = (limpio == "").sum()
    na_disfrazados = limpio.str.lower().isin(["na", "n/a", "null", "none", ""]).sum()

    print('Vacios o  solo espacios:', vacios_espacios)
    print('Posibles NA/nulos disfrazados:', na_disfrazados)
    print(df[col].value_counts(dropna= False))
    print()


# Analisis de duplicados para determinar si es necesario realizar alguna limpieza de datos. 
print(df.duplicated().sum())
print(df.info())
print((df.describe))


# Exportacion del  data set 
df.to_csv("datos_limpios.csv", index=False)


