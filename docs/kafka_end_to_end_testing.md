

# Kafka End-to-End Integration Testing



## 1. Overview



This document describes the Kafka end-to-end testing and Kafka-to-Snowflake integration implemented in the AtmoSync project.



The testing and integration workflow covers:



\- Kafka broker connectivity.

\- Sensor data production using the Python Kafka producer.

\- Message delivery and consumption.

\- Sensor data validation.

\- Insertion of validated Kafka messages into Snowflake.

\- Manual Kafka offset management.

\- Error handling and database transaction rollback.

\- Automated testing of the integration.



## 2. Kafka Environment



Historical Docker-based Kafka testing configuration:



\- Kafka Version: Apache Kafka 4.4.0

\- Docker Image: apache/kafka:4.4.0

\- Container Name: atmosync-kafka

\- Published Port: 9092

\- Topic: atmosync-sensor-data



The Docker-based broker testing used port 9092.



### Current Python Consumer Configuration



The Kafka consumer uses the following configuration:



\- Default Kafka Broker: localhost:9094

\- Kafka Topic: atmosync-sensor-data

\- Consumer Group: atmosync-consumer-group

\- Offset Management: Manual commits



The broker address can also be configured through the KAFKA\_SERVER environment variable.



## 3. Kafka Producer Testing



Producer file: `src/kafka\_producer.py`



Run the producer:



```bash

python src/kafka\_producer.py

```



The producer generates sensor readings containing:



\- container\_id

\- commodity

\- temperature\_c

\- humidity\_pct

\- vibration

\- timestamp



Sensor readings are serialized as JSON and sent to the Kafka topic `atmosync-sensor-data`.



## 4. Kafka Consumer and Sensor Validation



Consumer file: `src/kafka\_consumer.py`



Validator file: `src/sensor\_data\_validator.py`



Test file: `tests/test\_sensor\_data\_validator.py`



The consumer receives Kafka messages, deserializes JSON data and validates the sensor readings.



Invalid messages are rejected. Valid messages proceed to the Snowflake insertion process.



### Sensor Validation Test Cases



\- Valid sensor data.

\- Missing required field.

\- Humidity below the allowed range.

\- Humidity above the allowed range.

\- Negative vibration.



Execute the tests:



```bash

python -m pytest tests/test\_sensor\_data\_validator.py -v

```



Result: 5 sensor validation tests passed.



## 5. Kafka-to-Snowflake Integration



Integration file: `src/kafka\_to\_snowflake.py`



The Kafka consumer integrates with Snowflake to store validated sensor readings.



Target Snowflake table:



`ATMOSYNC\_DB.RAW\_DATA.SENSOR\_DATA`



### Processing Workflow



1\. The Kafka consumer receives a sensor message.

2\. The message is deserialized and validated.

3\. Invalid messages are rejected.

4\. Valid sensor records are inserted into Snowflake.

5\. The database transaction is committed after successful insertion.

6\. The Kafka offset is committed only after successful database insertion.

7\. If insertion fails, the database transaction is rolled back and the Kafka offset is not committed.



The consumer uses manual offset commits to prevent messages from being acknowledged before successful database insertion.



### Error Handling



\- Invalid sensor messages are rejected.

\- Database insertion failures trigger transaction rollback.

\- Kafka offsets are not committed when database insertion fails.

\- The consumer can retry the uncommitted message after restart.

\- Database cursors and connections are closed after processing.



## 6. Live Integration Verification



The Kafka-to-Snowflake integration was verified on November 25, 2026.



A test sensor message for container CONT002 carrying Wheat sensor data was sent through Kafka.



The consumer reported:



\- Sensor record inserted successfully.

\- Kafka message successfully processed.



The corresponding sensor record was retrieved from the Snowflake SENSOR\_DATA table.



This confirmed successful Kafka message consumption and Snowflake insertion.



## 7. Automated Test Coverage



The project contains automated tests for the following modules:



| Test Module | Test Cases |

|---|---:|

| Commodity Price Analysis | 11 |

| Kafka Consumer | 8 |

| Kafka-to-Snowflake | 3 |

| Net Profit Calculator | 5 |

| Sensor Data Validator | 3 |

| Spoilage Risk | 10 |

| \*\*Total\*\* | \*\*40\*\* |



Note: The sensor validator has three pytest test functions; the parametrized humidity test produces two test cases, resulting in five validation test executions in the earlier targeted validation run.



Run the complete test suite:



```bash

python -m pytest -v

```



### Latest Full Test Result



Execution date: November 28, 2026



Result:



`40 passed, 218 warnings in 9.00s`



All 40 automated tests passed successfully.



The warnings were dependency deprecation warnings from the Kafka library and importlib resources.



## 8. Final Conclusion



Kafka end-to-end testing and Kafka-to-Snowflake integration have been implemented and verified in AtmoSync.



The integration successfully transfers validated Kafka sensor messages into Snowflake.



Manual offset commits ensure that messages are acknowledged only after successful database insertion.



Automated tests cover sensor validation, Kafka consumer behavior, Snowflake insertion, rollback handling and other project modules.



Overall Result: Kafka-to-Snowflake integration successfully implemented, live verified and supported by 40 passing automated tests.
