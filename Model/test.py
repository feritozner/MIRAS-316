import pandas as pd
# payload_features.py dosyanızı import ettiğinizi varsayıyorum
from payload_features import features, features_df
df_test = pd.DataFrame({"payload": ["?0", "1'", "normal"]})
features_df = features(df_test)
print(features_df[['len', 'special_ratio', 'alpha_ratio', 'n_sqli', 'r_sqli']])