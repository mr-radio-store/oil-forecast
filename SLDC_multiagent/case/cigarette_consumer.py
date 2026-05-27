def estimate_usage():
    # Parameters based on 2026 Japan Health Data
    smoking_rate = 0.139
    population = 123000000
    avg_per_day = 15

    total_daily = (population * smoking_rate) * avg_per_day
    print(f'Estimated Daily Consumption: {total_daily:,.0f} cigarettes')

if __name__ == '__main__':
    estimate_usage()