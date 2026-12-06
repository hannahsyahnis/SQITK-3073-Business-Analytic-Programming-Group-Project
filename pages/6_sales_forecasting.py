import plotly.graph_objects as go
import streamlit as st
from src.dashboard_utils import plot, query, table

st.title("Sales Forecasting")
st.caption("Weekly net product sales for all countries and products. Sidebar filters do not "
           "apply because the models were trained on total sales.")

history = query("SELECT * FROM weekly_sales")
test = query("SELECT * FROM forecast_test")
future = query("SELECT * FROM forecast_future")
results = query("SELECT * FROM model_metrics")
selected = future["model"].iloc[0]
score = results[(results["stage"] == "Test") & (results["model"] == selected)].iloc[0]

st.subheader(f"Selected Model: {selected}")
cols = st.columns(3)
cols[0].metric("Test MAE", f"£{score['MAE']:,.0f}")
cols[1].metric("Test RMSE", f"£{score['RMSE']:,.0f}")
cols[2].metric("Test MAPE", f"{score['MAPE_%']:.2f}%")

figure = go.Figure()
figure.add_scatter(x=history["week"], y=history["net_sales"], name="Historical (actual)")
figure.add_scatter(x=test["week"], y=test[selected], name="Predicted (test)", mode="lines+markers")
figure.add_scatter(x=future["week"], y=future["forecast"], name="Forecast",
                   mode="lines+markers", line={"dash": "dash"})
figure.update_layout(title="Actual, Predicted and Forecast Weekly Sales", yaxis_title="GBP")
plot(figure)

st.subheader("Model Performance")
for stage in ["Validation", "Test"]:
    st.write(f"**{stage} results**")
    table(results[results["stage"] == stage].drop(columns=["stage", "selected"]).sort_values("MAE"))
st.write("The model was selected on validation results only. Linear Regression scored better on "
         "the test weeks and should be monitored as a challenger model.")

st.subheader("13-Week Forecast After the End of the Dataset")
table(future[["week", "forecast"]])

st.subheader("Business Recommendations")
st.markdown("""
- Use the weekly forecast as a sales target and compare it with actual sales.
- Time purchasing ahead of the expected peak, using the product page for product mix.
- Plan campaigns for the quieter weeks from January to March.
""")
st.warning("Limitations: about two years of history; the model repeats last year and ignores "
           "growth and promotions. The zero forecast for the week of 26 December assumes a "
           "closure similar to the previous year.")