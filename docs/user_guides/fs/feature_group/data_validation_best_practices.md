# Best practices

Below is a set of recommendations and code snippets to help our users follow best practices when it comes to integrating a data validation step in your feature engineering pipelines.
Rather than being prescriptive, we want to showcase how the API and configuration options can help adapt validation to your use-case.

## Development

Data validation is generally considered to be a production-only feature and as such is often only setup once a project has reached the end of the development phase.
At Hopsworks, we think there is a lot of value in setting up validation during early development.
That's why we made it quick to get started and ensured that by default data validation is never an obstacle to inserting data.

### Validate Early

As often with data validation, the best piece of advice is to set it up early in your development process.
Use this phase to build a history you can then use when it becomes time to set quality requirements for a project in production.
We made a code snippet to help you get started quickly:

```python
import pandas as pd
import great_expectations as gx
from great_expectations.expectations.expectation_configuration import (
    ExpectationConfiguration,
)

# Load sample data.
# Replace it with your own!
my_data_df = pd.read_csv(
    "https://repo.hops.works/master/hopsworks-tutorials/data/card_fraud_data/credit_cards.csv"
)

# Build a starter Expectation Suite that asserts every column exists and is
# not null. This is a useful baseline; tighten it as you learn the data.
# Build the list first and pass it to the constructor: GE 1.x's
# add_expectation_configuration() deduplicates expect_column_to_exist entries,
# but the constructor's expectations= argument preserves every entry.
expectations = []
for column in my_data_df.columns:
    expectations.append(
        ExpectationConfiguration(
            type="expect_column_to_exist", kwargs={"column": column}
        )
    )
    expectations.append(
        ExpectationConfiguration(
            type="expect_column_values_to_not_be_null", kwargs={"column": column}
        )
    )
expectation_suite = gx.ExpectationSuite(
    name="credit_cards_baseline", expectations=expectations
)

# Create a Feature Group on Hopsworks with the suite attached.
# Don't forget to change the primary key!
my_validated_data_fg = fs.get_or_create_feature_group(
    name="my_validated_data_fg",
    version=1,
    description="My data",
    primary_key=["cc_num"],
    expectation_suite=expectation_suite,
)
```

Any data you insert in the Feature Group from now will be validated and a report will be uploaded to Hopsworks.

```python
# Insert and validate your data
insert_job, validation_report = my_validated_data_fg.insert(my_data_df)
```

Great Expectations 0.18.x shipped a `BasicSuiteBuilderProfiler` that auto-generated a starter suite from a sample DataFrame.
That profiler was removed in 1.0 with no in-tree replacement, so the snippet above builds a minimal suite by hand.
For real workloads, iterate on it: add `expect_column_(min/max/mean/stdev)_to_be_between`, `expect_column_values_to_be_unique`, and similar checks as you understand the distributions.

Attaching the suite when creating the Feature Group ensures every piece of data finding its way into Hopsworks gets validated.
Hopsworks defaults to its `"ALWAYS"` ingestion policy, meaning data is ingested whether validation succeeds or not.
This way data validation is not a barrier, just a monitoring tool.

### Identify Unreliable Features

Once you setup data validation, every insertion will upload a validation report to Hopsworks.
Identifying Features which often have null values or wild statistical variations can help detecting unreliable Features that need refinements or should be avoided.
Here are a few expectations you might find useful:

- `expect_column_values_to_not_be_null`
- `expect_column_(min/max/mean/stdev)_to_be_between`
- `expect_column_values_to_be_unique`

### Get the stakeholders involved

Hopsworks UI helps involve every project stakeholder by enabling both setting and monitoring of data quality requirements.
No coding skills needed! You can monitor data quality requirements by checking out the validation reports and results on the Feature Group page.

If you need to set or edit the existing requirements, you can go on the Feature Group edit page.
The Expectation suite section allows you to edit individual expectations and set success parameters that match ever changing business requirements.

## Production

Models in production require high-quality data to make accurate predictions for your customers.
Hopsworks can use your Expectation Suite as a gatekeeper to make it simple to prevent low-quality data to make its way into production.
Below are some simple tips and snippets to make the most of your data validation when your project is ready to enter its production phase.

### Be Strict in Production

Whether you use an existing or create a new (recommended) Feature Group for production, we recommend you set the validation ingestion policy of your Expectation Suite to `"STRICT"`.

```python
fg_prod.save_expectation_suite(my_suite, validation_ingestion_policy="STRICT")
```

In this setup, Hopsworks will abort inserting a DataFrame that does not successfully fulfill all expectations in the attached Expectation Suite.
This ensures data quality standards are upheld for every insertion and provide downstream users with strong guarantees.

### Avoid Data Loss on materialization jobs

Aborting insertions of DataFrames which do not satisfy the data quality standards can lead to data loss in your materialization job.
To avoid such loss we recommend creating a duplicate Feature Group with the same Expectation Suite in `"ALWAYS"` mode which will hold the rejected data.
When `fg_prod` rejects a DataFrame, `insert` raises a [`DataValidationException`][hopsworks.client.exceptions.DataValidationException] instead of returning, so catch it to write the DataFrame to the duplicate:

```python
from hopsworks.client.exceptions import DataValidationException


try:
    fg_prod.insert(df)
except DataValidationException:
    fg_rejected.insert(df)
```

If both Feature Groups have a validation failure alert, a rejected DataFrame fires both, since the duplicate validates it against the same Expectation Suite and it fails there too, even though `"ALWAYS"` ingests it.

### Take Advantage of the Validation History

You can easily retrieve the validation history of a specific expectation to export it to your favourite visualisation tool.
You can filter on time and on whether insertion was successful or not.

```python
validation_history = fg.get_validation_history(
    expectation_id=my_id, filter_by=["REJECTED", "UNKNOWN"], ge_type=False
)

timeseries = pd.DataFrame(
    {
        "observed_value": [
            res.result["observed_value"] for res in validation_history
        ],
        "validation_time": [res.validation_time for res in validation_history],
    }
)

# export to your preferred Dashboard
```

### Setup Alerts

While checking your feature engineering pipeline executed properly in the morning can be good enough in the development phase, it won't make the cut for demanding production use-cases.
In Hopsworks, you can set up alerts on the outcome of data validation.
When an insert saves a validation report, the validation success trigger fires if the data passes the Expectation Suite and the validation failure trigger fires if it fails, under both the `"ALWAYS"` and `"STRICT"` ingestion policies.
The validation warning trigger never fires, since a validation report only passes or fails.

First you will need to configure your preferred communication endpoint: slack, email or pagerduty.
Check out [this page](../../../setup_installation/admin/alert.md) for more information on how to set it up.
A typical use-case would be a validation failure alert on your production Feature Group in `"STRICT"` mode, so you know when an insert was rejected.
Here is a quick walkthrough:

1. Go to the Feature Group page in the UI
2. Scroll down and click on the `Add an alert` button.
3. Choose the trigger, receiver and severity and click save.

## Conclusion

Hopsworks extends Great Expectations by automatically running the validation, persisting the reports along your data and allowing you to monitor data quality in its UI.
How you decide to make use of these tools depends on your application and requirements.
Whether in development or in production, real-time or batch, we think there is configuration that will work for your team.
Check out our [quick hands-on tutorial](https://colab.research.google.com/github/logicalclocks/hopsworks-tutorials/blob/master/integrations/great_expectations/fraud_batch_data_validation.ipynb) to start applying what you learned so far.
