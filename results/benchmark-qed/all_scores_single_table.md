# BenchmarkQED Reference-Based Evaluation - All Scores

**Criteria:** Correctness (Corr) and Completeness (Comp) scored 1-10

**Trials:** Each query evaluated 4 times (T0-T3), with averages shown

| # | Question | Vector T0 | Vector T1 | Vector T2 | Vector T3 | Vector Avg | CPG T0 | CPG T1 | CPG T2 | CPG T3 | CPG Avg | Hybrid T0 | Hybrid T1 | Hybrid T2 | Hybrid T3 | Hybrid Avg |
|---|----------|-----------|-----------|-----------|-----------|------------|--------|--------|--------|--------|---------|-----------|-----------|-----------|-----------|------------|
| 1 | Analyze the overall architecture of the HelloWorldApp. What ... | 8 C | 8 C | 8 C | 8 C | **8.00 C** | 3 C | 5 C | 4 C | 3 C | **3.75 C** | 5 C | 6 C | 6 C | 6 C | **5.75 C** |
|  |  | 5 Co | 6 Co | 6 Co | 6 Co | **5.75 Co** | 2 Co | 3 Co | 2 Co | 2 Co | **2.25 Co** | 4 Co | 4 Co | 4 Co | 5 Co | **4.25 Co** |
| 2 | Find all classes in the HelloWorldApp that implement specifi... | 7 C | 9 C | 7 C | 7 C | **7.50 C** | 9 C | 8 C | 9 C | 9 C | **8.75 C** | 5 C | 6 C | 5 C | 6 C | **5.50 C** |
|  |  | 5 Co | 6 Co | 5 Co | 6 Co | **5.50 Co** | 5 Co | 4 Co | 4 Co | 4 Co | **4.25 Co** | 5 Co | 6 Co | 5 Co | 5 Co | **5.25 Co** |
| 3 | What are the dependencies and relationships between differen... | 6 C | 4 C | 6 C | 5 C | **5.25 C** | 1 C | 1 C | 1 C | 1 C | **1.00 C** | 8 C | 6 C | 7 C | 7 C | **7.00 C** |
|  |  | 4 Co | 4 Co | 4 Co | 4 Co | **4.00 Co** | 1 Co | 1 Co | 1 Co | 1 Co | **1.00 Co** | 5 Co | 4 Co | 4 Co | 4 Co | **4.25 Co** |
| 4 | Analyze the class hierarchy and inheritance structure in the... | 7 C | 5 C | 6 C | 4 C | **5.50 C** | 8 C | 4 C | 8 C | 5 C | **6.25 C** | 5 C | 5 C | 5 C | 5 C | **5.00 C** |
|  |  | 3 Co | 3 Co | 3 Co | 4 Co | **3.25 Co** | 2 Co | 2 Co | 2 Co | 2 Co | **2.00 Co** | 4 Co | 5 Co | 4 Co | 5 Co | **4.50 Co** |
| 5 | What are the key methods in the HelloWorldApp and their cycl... | 3 C | 4 C | 4 C | 3 C | **3.50 C** | 3 C | 3 C | 3 C | 3 C | **3.00 C** | 5 C | 5 C | 5 C | 5 C | **5.00 C** |
|  |  | 3 Co | 4 Co | 4 Co | 4 Co | **3.75 Co** | 2 Co | 2 Co | 2 Co | 2 Co | **2.00 Co** | 2 Co | 3 Co | 2 Co | 3 Co | **2.50 Co** |
| 6 | What is the core business logic of the HelloWorldApp? How do... | 8 C | 8 C | 8 C | 6 C | **7.50 C** | 6 C | 5 C | 6 C | 7 C | **6.00 C** | 9 C | 7 C | 7 C | 7 C | **7.50 C** |
|  |  | 5 Co | 4 Co | 4 Co | 4 Co | **4.25 Co** | 2 Co | 3 Co | 2 Co | 2 Co | **2.25 Co** | 3 Co | 3 Co | 3 Co | 4 Co | **3.25 Co** |
| 7 | Trace the data flow through the HelloWorldApp from Manager t... | 6 C | 6 C | 5 C | 6 C | **5.75 C** | 4 C | 4 C | 4 C | 3 C | **3.75 C** | 6 C | 7 C | 6 C | 7 C | **6.50 C** |
|  |  | 3 Co | 4 Co | 3 Co | 4 Co | **3.50 Co** | 2 Co | 2 Co | 2 Co | 3 Co | **2.25 Co** | 3 Co | 4 Co | 3 Co | 4 Co | **3.50 Co** |
| 8 | How do the workers communicate with the Manager in the Hello... | 4 C | 8 C | 4 C | 8 C | **6.00 C** | 2 C | 2 C | 2 C | 2 C | **2.00 C** | 6 C | 5 C | 6 C | 6 C | **5.75 C** |
|  |  | 3 Co | 4 Co | 3 Co | 4 Co | **3.50 Co** | 1 Co | 2 Co | 1 Co | 1 Co | **1.25 Co** | 4 Co | 4 Co | 4 Co | 4 Co | **4.00 Co** |
| 9 | How is the WorkerFactory used in the HelloWorldApp and what ... | 8 C | 7 C | 8 C | 7 C | **7.50 C** | 4 C | 7 C | 5 C | 7 C | **5.75 C** | 5 C | 5 C | 7 C | 5 C | **5.50 C** |
|  |  | 4 Co | 4 Co | 4 Co | 5 Co | **4.25 Co** | 2 Co | 2 Co | 2 Co | 2 Co | **2.00 Co** | 3 Co | 4 Co | 4 Co | 4 Co | **3.75 Co** |
| 10 | How does the notification system work in the HelloWorldApp? | 6 C | 6 C | 6 C | 6 C | **6.00 C** | 4 C | 5 C | 4 C | 5 C | **4.50 C** | 7 C | 7 C | 7 C | 6 C | **6.75 C** |
|  |  | 3 Co | 3 Co | 3 Co | 3 Co | **3.00 Co** | 1 Co | 2 Co | 1 Co | 2 Co | **1.50 Co** | 3 Co | 4 Co | 3 Co | 4 Co | **3.50 Co** |
| 11 | What error handling mechanisms are present in the HelloWorld... | 5 C | 5 C | 5 C | 7 C | **5.50 C** | 7 C | 7 C | 7 C | 7 C | **7.00 C** | 8 C | 6 C | 7 C | 6 C | **6.75 C** |
|  |  | 2 Co | 3 Co | 2 Co | 2 Co | **2.25 Co** | 2 Co | 3 Co | 2 Co | 3 Co | **2.50 Co** | 4 Co | 4 Co | 4 Co | 4 Co | **4.00 Co** |
| 12 | Assess the code quality of the HelloWorldApp. What are the m... | 4 C | 3 C | 4 C | 3 C | **3.50 C** | 2 C | 2 C | 3 C | 3 C | **2.50 C** | 5 C | 3 C | 4 C | 4 C | **4.00 C** |
|  |  | 3 Co | 3 Co | 3 Co | 3 Co | **3.00 Co** | 2 Co | 2 Co | 2 Co | 2 Co | **2.00 Co** | 3 Co | 3 Co | 3 Co | 3 Co | **3.00 Co** |
| 13 | What are the performance characteristics and potential bottl... | 4 C | 7 C | 4 C | 8 C | **5.75 C** | 1 C | 1 C | 1 C | 1 C | **1.00 C** | 6 C | 5 C | 6 C | 5 C | **5.50 C** |
|  |  | 3 Co | 4 Co | 3 Co | 3 Co | **3.25 Co** | 1 Co | 1 Co | 1 Co | 1 Co | **1.00 Co** | 3 Co | 4 Co | 3 Co | 3 Co | **3.25 Co** |
| 14 | What security vulnerabilities or concerns exist in the Hello... | 3 C | 3 C | 3 C | 3 C | **3.00 C** | 1 C | 2 C | 1 C | 1 C | **1.25 C** | 4 C | 4 C | 5 C | 4 C | **4.25 C** |
|  |  | 2 Co | 2 Co | 2 Co | 2 Co | **2.00 Co** | 1 Co | 1 Co | 1 Co | 1 Co | **1.00 Co** | 2 Co | 3 Co | 2 Co | 2 Co | **2.25 Co** |
| 15 | How maintainable is the HelloWorldApp code? What would make ... | 4 C | 4 C | 4 C | 4 C | **4.00 C** | 3 C | 3 C | 3 C | 4 C | **3.25 C** | 5 C | 5 C | 5 C | 6 C | **5.25 C** |
|  |  | 2 Co | 3 Co | 3 Co | 3 Co | **2.75 Co** | 1 Co | 2 Co | 2 Co | 2 Co | **1.75 Co** | 3 Co | 3 Co | 3 Co | 3 Co | **3.00 Co** |
| 16 | What testing strategies would be appropriate for the HelloWo... | 6 C | 5 C | 7 C | 5 C | **5.75 C** | 3 C | 4 C | 3 C | 4 C | **3.50 C** | 6 C | 6 C | 7 C | 6 C | **6.25 C** |
|  |  | 3 Co | 3 Co | 3 Co | 3 Co | **3.00 Co** | 2 Co | 2 Co | 2 Co | 2 Co | **2.00 Co** | 3 Co | 4 Co | 3 Co | 4 Co | **3.50 Co** |
| 17 | How would you refactor the HelloWorldApp to use async/await ... | 4 C | 5 C | 4 C | 6 C | **4.75 C** | 3 C | 3 C | 3 C | 3 C | **3.00 C** | 5 C | 7 C | 6 C | 7 C | **6.25 C** |
|  |  | 2 Co | 3 Co | 3 Co | 3 Co | **2.75 Co** | 2 Co | 2 Co | 2 Co | 2 Co | **2.00 Co** | 3 Co | 3 Co | 3 Co | 4 Co | **3.25 Co** |
| 18 | How would you improve error handling in the HelloWorldApp wi... | 6 C | 5 C | 5 C | 4 C | **5.00 C** | 2 C | 3 C | 2 C | 3 C | **2.50 C** | 5 C | 5 C | 6 C | 5 C | **5.25 C** |
|  |  | 3 Co | 3 Co | 3 Co | 3 Co | **3.00 Co** | 1 Co | 2 Co | 1 Co | 2 Co | **1.50 Co** | 3 Co | 3 Co | 3 Co | 3 Co | **3.00 Co** |
| 19 | How would you integrate comprehensive logging throughout the... | 5 C | 5 C | 6 C | 5 C | **5.25 C** | 2 C | 2 C | 2 C | 2 C | **2.00 C** | 5 C | 5 C | 5 C | 5 C | **5.00 C** |
|  |  | 3 Co | 3 Co | 3 Co | 3 Co | **3.00 Co** | 1 Co | 2 Co | 1 Co | 2 Co | **1.50 Co** | 2 Co | 3 Co | 2 Co | 3 Co | **2.50 Co** |
| 20 | How would you add configuration management to the HelloWorld... | 2 C | 3 C | 2 C | 3 C | **2.50 C** | 3 C | 3 C | 3 C | 3 C | **3.00 C** | 5 C | 5 C | 5 C | 5 C | **5.00 C** |
|  |  | 2 Co | 2 Co | 2 Co | 3 Co | **2.25 Co** | 1 Co | 1 Co | 1 Co | 1 Co | **1.00 Co** | 3 Co | 3 Co | 3 Co | 3 Co | **3.00 Co** |
| 21 | How would you implement dependency injection in the HelloWor... | 6 C | 6 C | 6 C | 6 C | **6.00 C** | 2 C | 2 C | 2 C | 2 C | **2.00 C** | 6 C | 6 C | 6 C | 6 C | **6.00 C** |
|  |  | 3 Co | 3 Co | 2 Co | 3 Co | **2.75 Co** | 1 Co | 1 Co | 1 Co | 1 Co | **1.00 Co** | 3 Co | 3 Co | 3 Co | 3 Co | **3.00 Co** |
| 22 | How would you add a priority system to the workers in the He... | 6 C | 6 C | 6 C | 7 C | **6.25 C** | 5 C | 5 C | 4 C | 4 C | **4.50 C** | 7 C | 6 C | 5 C | 5 C | **5.75 C** |
|  |  | 3 Co | 3 Co | 3 Co | 3 Co | **3.00 Co** | 1 Co | 2 Co | 2 Co | 2 Co | **1.75 Co** | 3 Co | 3 Co | 3 Co | 3 Co | **3.00 Co** |
| 23 | How would you add worker status tracking to the HelloWorldAp... | 4 C | 5 C | 5 C | 6 C | **5.00 C** | 3 C | 2 C | 3 C | 2 C | **2.50 C** | 3 C | 4 C | 4 C | 5 C | **4.00 C** |
|  |  | 2 Co | 3 Co | 2 Co | 3 Co | **2.50 Co** | 1 Co | 1 Co | 1 Co | 2 Co | **1.25 Co** | 2 Co | 2 Co | 2 Co | 3 Co | **2.25 Co** |
| 24 | How would you add result collection and aggregation to the H... | 4 C | 4 C | 5 C | 5 C | **4.50 C** | 3 C | 2 C | 3 C | 2 C | **2.50 C** | 4 C | 5 C | 4 C | 5 C | **4.50 C** |
|  |  | 2 Co | 3 Co | 2 Co | 3 Co | **2.50 Co** | 1 Co | 1 Co | 1 Co | 1 Co | **1.00 Co** | 2 Co | 3 Co | 2 Co | 3 Co | **2.50 Co** |
| 25 | How would you add parallel processing capabilities to the He... | 7 C | 7 C | 6 C | 7 C | **6.75 C** | 5 C | 8 C | 6 C | 8 C | **6.75 C** | 7 C | 8 C | 7 C | 8 C | **7.50 C** |
|  |  | 3 Co | 4 Co | 3 Co | 4 Co | **3.50 Co** | 2 Co | 2 Co | 2 Co | 2 Co | **2.00 Co** | 3 Co | 4 Co | 3 Co | 4 Co | **3.50 Co** |
| 26 | How would you add worker lifecycle management to the HelloWo... | 3 C | 3 C | 4 C | 3 C | **3.25 C** | 3 C | 2 C | 3 C | 3 C | **2.75 C** | 5 C | 6 C | 6 C | 6 C | **5.75 C** |
|  |  | 2 Co | 3 Co | 2 Co | 3 Co | **2.50 Co** | 1 Co | 2 Co | 1 Co | 1 Co | **1.25 Co** | 3 Co | 3 Co | 3 Co | 3 Co | **3.00 Co** |
| 27 | How would you modernize the HelloWorldApp to use .NET 9 feat... | 5 C | 3 C | 4 C | 5 C | **4.25 C** | 1 C | 1 C | 1 C | 1 C | **1.00 C** | 3 C | 5 C | 3 C | 6 C | **4.25 C** |
|  |  | 2 Co | 3 Co | 2 Co | 3 Co | **2.50 Co** | 1 Co | 1 Co | 1 Co | 1 Co | **1.00 Co** | 2 Co | 3 Co | 2 Co | 3 Co | **2.50 Co** |
| 28 | How would you update the HelloWorldApp to use modern design ... | 5 C | 5 C | 4 C | 4 C | **4.50 C** | 3 C | 4 C | 3 C | 4 C | **3.50 C** | 4 C | 6 C | 5 C | 5 C | **5.00 C** |
|  |  | 2 Co | 3 Co | 2 Co | 3 Co | **2.50 Co** | 1 Co | 2 Co | 2 Co | 2 Co | **1.75 Co** | 2 Co | 3 Co | 2 Co | 3 Co | **2.50 Co** |
| 29 | How would you convert the HelloWorldApp to a web API? | 6 C | 7 C | 6 C | 7 C | **6.50 C** | 3 C | 3 C | 3 C | 3 C | **3.00 C** | 5 C | 7 C | 6 C | 7 C | **6.25 C** |
|  |  | 2 Co | 3 Co | 2 Co | 3 Co | **2.50 Co** | 1 Co | 1 Co | 1 Co | 1 Co | **1.00 Co** | 3 Co | 4 Co | 3 Co | 4 Co | **3.50 Co** |
| 30 | How would you make the HelloWorldApp cloud-native? | 3 C | 6 C | 3 C | 6 C | **4.50 C** | 2 C | 5 C | 2 C | 4 C | **3.25 C** | 7 C | 7 C | 6 C | 8 C | **7.00 C** |
|  |  | 2 Co | 2 Co | 2 Co | 2 Co | **2.00 Co** | 1 Co | 2 Co | 1 Co | 2 Co | **1.50 Co** | 3 Co | 4 Co | 3 Co | 4 Co | **3.50 Co** |
| 31 | How would you implement reactive programming patterns in the... | 5 C | 6 C | 4 C | 6 C | **5.25 C** | 3 C | 3 C | 3 C | 3 C | **3.00 C** | 6 C | 6 C | 6 C | 6 C | **6.00 C** |
|  |  | 2 Co | 3 Co | 2 Co | 3 Co | **2.50 Co** | 1 Co | 1 Co | 1 Co | 1 Co | **1.00 Co** | 2 Co | 3 Co | 2 Co | 3 Co | **2.50 Co** |
| 32 | What potential null reference issues exist in the HelloWorld... | 5 C | 5 C | 4 C | 5 C | **4.75 C** | 2 C | 2 C | 2 C | 2 C | **2.00 C** | 3 C | 5 C | 3 C | 5 C | **4.00 C** |
|  |  | 3 Co | 4 Co | 3 Co | 3 Co | **3.25 Co** | 1 Co | 2 Co | 1 Co | 2 Co | **1.50 Co** | 3 Co | 4 Co | 3 Co | 4 Co | **3.50 Co** |
| 33 | Are there any resource leaks or disposal issues in the Hello... | 7 C | 6 C | 6 C | 5 C | **6.00 C** | 5 C | 5 C | 6 C | 5 C | **5.25 C** | 5 C | 5 C | 5 C | 6 C | **5.25 C** |
|  |  | 3 Co | 4 Co | 3 Co | 3 Co | **3.25 Co** | 2 Co | 2 Co | 2 Co | 2 Co | **2.00 Co** | 2 Co | 2 Co | 2 Co | 2 Co | **2.00 Co** |
| 34 | What potential concurrency issues exist in the HelloWorldApp... | 5 C | 3 C | 5 C | 3 C | **4.00 C** | 3 C | 3 C | 3 C | 3 C | **3.00 C** | 6 C | 5 C | 6 C | 6 C | **5.75 C** |
|  |  | 3 Co | 4 Co | 3 Co | 4 Co | **3.50 Co** | 2 Co | 2 Co | 2 Co | 2 Co | **2.00 Co** | 2 Co | 2 Co | 2 Co | 3 Co | **2.25 Co** |
| 35 | How would you integrate the HelloWorldApp with a database? | 2 C | 3 C | 5 C | 3 C | **3.25 C** | 2 C | 2 C | 2 C | 3 C | **2.25 C** | 5 C | 8 C | 5 C | 8 C | **6.50 C** |
|  |  | 2 Co | 2 Co | 2 Co | 2 Co | **2.00 Co** | 1 Co | 1 Co | 1 Co | 1 Co | **1.00 Co** | 2 Co | 3 Co | 2 Co | 3 Co | **2.50 Co** |
| 36 | How would you integrate the HelloWorldApp with a message que... | 5 C | 6 C | 7 C | 5 C | **5.75 C** | 1 C | 1 C | 1 C | 1 C | **1.00 C** | 3 C | 6 C | 3 C | 4 C | **4.00 C** |
|  |  | 3 Co | 3 Co | 3 Co | 3 Co | **3.00 Co** | 1 Co | 1 Co | 1 Co | 1 Co | **1.00 Co** | 3 Co | 3 Co | 2 Co | 3 Co | **2.75 Co** |
| 37 | How would you integrate the HelloWorldApp with external APIs... | 5 C | 4 C | 5 C | 5 C | **4.75 C** | 5 C | 10 C | 2 C | 3 C | **5.00 C** | 4 C | 3 C | 5 C | 4 C | **4.00 C** |
|  |  | 2 Co | 3 Co | 2 Co | 3 Co | **2.50 Co** | 1 Co | 1 Co | 1 Co | 1 Co | **1.00 Co** | 2 Co | 2 Co | 1 Co | 2 Co | **1.75 Co** |
| 38 | What is the exact method signature of the CreateWorkers meth... | 10 C | 10 C | 10 C | 10 C | **10.00 C** | 10 C | 10 C | 10 C | 10 C | **10.00 C** | 10 C | 10 C | 10 C | 10 C | **10.00 C** |
|  |  | 10 Co | 10 Co | 10 Co | 10 Co | **10.00 Co** | 10 Co | 10 Co | 10 Co | 10 Co | **10.00 Co** | 10 Co | 10 Co | 10 Co | 10 Co | **10.00 Co** |
| 39 | Which specific classes are instantiated and returned by the ... | 10 C | 10 C | 10 C | 10 C | **10.00 C** | 1 C | 1 C | 1 C | 1 C | **1.00 C** | 10 C | 10 C | 10 C | 10 C | **10.00 C** |
|  |  | 10 Co | 10 Co | 10 Co | 10 Co | **10.00 Co** | 1 Co | 1 Co | 1 Co | 1 Co | **1.00 Co** | 10 Co | 10 Co | 10 Co | 10 Co | **10.00 Co** |
| 40 | What is the exact namespace used by all classes in the Hello... | 10 C | 9 C | 10 C | 9 C | **9.50 C** | 6 C | 5 C | 5 C | 4 C | **5.00 C** | 9 C | 10 C | 9 C | 8 C | **9.00 C** |
|  |  | 8 Co | 8 Co | 9 Co | 8 Co | **8.25 Co** | 5 Co | 5 Co | 5 Co | 5 Co | **5.00 Co** | 9 Co | 7 Co | 7 Co | 6 Co | **7.25 Co** |
| 41 | What is the exact method signature of the FormatMessage meth... | 10 C | 10 C | 10 C | 10 C | **10.00 C** | 10 C | 10 C | 10 C | 10 C | **10.00 C** | 10 C | 10 C | 10 C | 10 C | **10.00 C** |
|  |  | 10 Co | 10 Co | 10 Co | 10 Co | **10.00 Co** | 10 Co | 10 Co | 10 Co | 10 Co | **10.00 Co** | 10 Co | 10 Co | 10 Co | 10 Co | **10.00 Co** |
| 42 | What interface does the Manager class implement? | 10 C | 10 C | 10 C | 10 C | **10.00 C** | 2 C | 3 C | 2 C | 3 C | **2.50 C** | 10 C | 10 C | 10 C | 10 C | **10.00 C** |
|  |  | 10 Co | 10 Co | 10 Co | 10 Co | **10.00 Co** | 2 Co | 3 Co | 2 Co | 3 Co | **2.50 Co** | 10 Co | 10 Co | 10 Co | 10 Co | **10.00 Co** |
| 43 | What is the exact return statement in the Helper.FormatMessa... | 3 C | 3 C | 2 C | 3 C | **2.75 C** | 1 C | 1 C | 1 C | 1 C | **1.00 C** | 10 C | 10 C | 10 C | 10 C | **10.00 C** |
|  |  | 2 Co | 2 Co | 2 Co | 2 Co | **2.00 Co** | 1 Co | 1 Co | 1 Co | 1 Co | **1.00 Co** | 10 Co | 10 Co | 10 Co | 10 Co | **10.00 Co** |
| 44 | What exact message does WorkerA send when calling the Notify... | 10 C | 10 C | 10 C | 10 C | **10.00 C** | 10 C | 10 C | 10 C | 10 C | **10.00 C** | 10 C | 10 C | 10 C | 10 C | **10.00 C** |
|  |  | 10 Co | 10 Co | 10 Co | 10 Co | **10.00 Co** | 10 Co | 10 Co | 10 Co | 10 Co | **10.00 Co** | 10 Co | 10 Co | 10 Co | 10 Co | **10.00 Co** |
| 45 | What are the exact two parameters passed to Helper.FormatMes... | 10 C | 10 C | 10 C | 10 C | **10.00 C** | 1 C | 1 C | 1 C | 1 C | **1.00 C** | 10 C | 10 C | 10 C | 10 C | **10.00 C** |
|  |  | 10 Co | 10 Co | 10 Co | 10 Co | **10.00 Co** | 1 Co | 1 Co | 1 Co | 1 Co | **1.00 Co** | 10 Co | 10 Co | 10 Co | 10 Co | **10.00 Co** |
| 46 | What exact text does WorkerC pass as the second parameter to... | 10 C | 10 C | 10 C | 10 C | **10.00 C** | 10 C | 10 C | 10 C | 10 C | **10.00 C** | 10 C | 10 C | 10 C | 10 C | **10.00 C** |
|  |  | 10 Co | 10 Co | 10 Co | 10 Co | **10.00 Co** | 10 Co | 10 Co | 10 Co | 10 Co | **10.00 Co** | 10 Co | 10 Co | 10 Co | 10 Co | **10.00 Co** |
| 47 | What is the exact console output message in Program.Main aft... | 1 C | 2 C | 1 C | 1 C | **1.25 C** | 1 C | 1 C | 1 C | 1 C | **1.00 C** | 1 C | 1 C | 1 C | 1 C | **1.00 C** |
|  |  | 2 Co | 3 Co | 3 Co | 3 Co | **2.75 Co** | 1 Co | 1 Co | 1 Co | 1 Co | **1.00 Co** | 1 Co | 1 Co | 1 Co | 1 Co | **1.00 Co** |
| 48 | What exact message does the Manager output when starting wor... | 8 C | 8 C | 8 C | 8 C | **8.00 C** | 10 C | 10 C | 10 C | 10 C | **10.00 C** | 10 C | 10 C | 10 C | 10 C | **10.00 C** |
|  |  | 10 Co | 10 Co | 10 Co | 10 Co | **10.00 Co** | 10 Co | 10 Co | 10 Co | 10 Co | **10.00 Co** | 10 Co | 10 Co | 10 Co | 10 Co | **10.00 Co** |
| 49 | How many methods does the IWorker interface define and what ... | 10 C | 10 C | 10 C | 9 C | **9.75 C** | 1 C | 1 C | 1 C | 1 C | **1.00 C** | 10 C | 10 C | 10 C | 10 C | **10.00 C** |
|  |  | 10 Co | 10 Co | 10 Co | 10 Co | **10.00 Co** | 1 Co | 1 Co | 1 Co | 1 Co | **1.00 Co** | 10 Co | 10 Co | 10 Co | 10 Co | **10.00 Co** |
| 50 | How many methods does the INotifier interface define and wha... | 8 C | 9 C | 7 C | 9 C | **8.25 C** | 1 C | 1 C | 1 C | 1 C | **1.00 C** | 10 C | 10 C | 10 C | 10 C | **10.00 C** |
|  |  | 10 Co | 10 Co | 10 Co | 10 Co | **10.00 Co** | 1 Co | 1 Co | 1 Co | 1 Co | **1.00 Co** | 10 Co | 10 Co | 10 Co | 10 Co | **10.00 Co** |
| 51 | What is the exact field type and access modifier for the not... | 10 C | 10 C | 10 C | 10 C | **10.00 C** | 10 C | 10 C | 10 C | 10 C | **10.00 C** | 10 C | 10 C | 10 C | 10 C | **10.00 C** |
|  |  | 10 Co | 9 Co | 10 Co | 9 Co | **9.50 Co** | 10 Co | 10 Co | 10 Co | 10 Co | **10.00 Co** | 10 Co | 8 Co | 10 Co | 8 Co | **9.00 Co** |
| 52 | Which classes in the project implement the IWorker interface... | 10 C | 10 C | 10 C | 10 C | **10.00 C** | 6 C | 6 C | 5 C | 6 C | **5.75 C** | 10 C | 10 C | 10 C | 10 C | **10.00 C** |
|  |  | 10 Co | 10 Co | 10 Co | 10 Co | **10.00 Co** | 6 Co | 6 Co | 6 Co | 6 Co | **6.00 Co** | 10 Co | 10 Co | 10 Co | 10 Co | **10.00 Co** |
| 53 | What is the exact namespace of the Helper class? | 10 C | 10 C | 10 C | 10 C | **10.00 C** | 7 C | 6 C | 6 C | 7 C | **6.50 C** | 10 C | 10 C | 10 C | 10 C | **10.00 C** |
|  |  | 10 Co | 10 Co | 10 Co | 10 Co | **10.00 Co** | 5 Co | 6 Co | 5 Co | 6 Co | **5.50 Co** | 10 Co | 10 Co | 10 Co | 10 Co | **10.00 Co** |
| 54 | In the Manager.Run() method, what exact method is called on ... | 10 C | 10 C | 10 C | 10 C | **10.00 C** | 10 C | 10 C | 10 C | 10 C | **10.00 C** | 10 C | 10 C | 10 C | 10 C | **10.00 C** |
|  |  | 10 Co | 10 Co | 10 Co | 10 Co | **10.00 Co** | 10 Co | 10 Co | 10 Co | 10 Co | **10.00 Co** | 10 Co | 10 Co | 10 Co | 10 Co | **10.00 Co** |
| 55 | What static method does WorkerA call to format its message? | 10 C | 10 C | 10 C | 10 C | **10.00 C** | 2 C | 1 C | 2 C | 1 C | **1.50 C** | 10 C | 10 C | 10 C | 10 C | **10.00 C** |
|  |  | 10 Co | 10 Co | 10 Co | 10 Co | **10.00 Co** | 1 Co | 1 Co | 1 Co | 1 Co | **1.00 Co** | 10 Co | 10 Co | 10 Co | 10 Co | **10.00 Co** |
| 56 | In Program.Main, what exact method is called on the manager ... | 10 C | 10 C | 9 C | 10 C | **9.75 C** | 2 C | 2 C | 2 C | 2 C | **2.00 C** | 10 C | 10 C | 10 C | 10 C | **10.00 C** |
|  |  | 10 Co | 10 Co | 10 Co | 10 Co | **10.00 Co** | 2 Co | 2 Co | 2 Co | 2 Co | **2.00 Co** | 10 Co | 10 Co | 10 Co | 10 Co | **10.00 Co** |
| 57 | Which class method formats the notification message that get... | 10 C | 10 C | 10 C | 10 C | **10.00 C** | 10 C | 10 C | 10 C | 10 C | **10.00 C** | 10 C | 10 C | 10 C | 10 C | **10.00 C** |
|  |  | 10 Co | 10 Co | 10 Co | 10 Co | **10.00 Co** | 10 Co | 10 Co | 10 Co | 10 Co | **10.00 Co** | 10 Co | 10 Co | 10 Co | 10 Co | **10.00 Co** |
| 58 | What is the exact constructor signature of WorkerB? | 10 C | 10 C | 10 C | 10 C | **10.00 C** | 7 C | 7 C | 7 C | 7 C | **7.00 C** | 10 C | 10 C | 10 C | 10 C | **10.00 C** |
|  |  | 10 Co | 10 Co | 10 Co | 10 Co | **10.00 Co** | 7 Co | 7 Co | 5 Co | 7 Co | **6.50 Co** | 10 Co | 10 Co | 10 Co | 10 Co | **10.00 Co** |
| 59 | Which worker classes have identical constructor patterns? | 10 C | 10 C | 10 C | 10 C | **10.00 C** | 10 C | 10 C | 10 C | 10 C | **10.00 C** | 10 C | 10 C | 10 C | 10 C | **10.00 C** |
|  |  | 10 Co | 10 Co | 10 Co | 10 Co | **10.00 Co** | 10 Co | 10 Co | 10 Co | 10 Co | **10.00 Co** | 10 Co | 10 Co | 10 Co | 10 Co | **10.00 Co** |
| 60 | What access modifier is used for all worker constructors? | 10 C | 10 C | 10 C | 10 C | **10.00 C** | 10 C | 10 C | 10 C | 10 C | **10.00 C** | 10 C | 10 C | 10 C | 10 C | **10.00 C** |
|  |  | 10 Co | 10 Co | 10 Co | 10 Co | **10.00 Co** | 10 Co | 10 Co | 10 Co | 10 Co | **10.00 Co** | 10 Co | 10 Co | 10 Co | 10 Co | **10.00 Co** |
| 61 | How many private fields does the Manager class have? | 10 C | 10 C | 10 C | 10 C | **10.00 C** | 10 C | 10 C | 10 C | 10 C | **10.00 C** | 10 C | 10 C | 10 C | 10 C | **10.00 C** |
|  |  | 10 Co | 10 Co | 10 Co | 10 Co | **10.00 Co** | 10 Co | 10 Co | 10 Co | 10 Co | **10.00 Co** | 10 Co | 10 Co | 10 Co | 10 Co | **10.00 Co** |
| 62 | What using statements are present in Program.cs? | 4 C | 2 C | 5 C | 3 C | **3.50 C** | 9 C | 10 C | 10 C | 10 C | **9.75 C** | 10 C | 10 C | 10 C | 10 C | **10.00 C** |
|  |  | 10 Co | 8 Co | 9 Co | 9 Co | **9.00 Co** | 10 Co | 10 Co | 10 Co | 10 Co | **10.00 Co** | 10 Co | 10 Co | 10 Co | 10 Co | **10.00 Co** |
| 63 | Which files contain System.Collections.Generic using stateme... | 2 C | 2 C | 2 C | 2 C | **2.00 C** | 6 C | 7 C | 6 C | 6 C | **6.25 C** | 2 C | 1 C | 2 C | 2 C | **1.75 C** |
|  |  | 1 Co | 1 Co | 1 Co | 1 Co | **1.00 Co** | 10 Co | 10 Co | 10 Co | 10 Co | **10.00 Co** | 1 Co | 1 Co | 1 Co | 1 Co | **1.00 Co** |
| 64 | What is the first using statement in Manager.cs? | 10 C | 10 C | 10 C | 10 C | **10.00 C** | 10 C | 10 C | 10 C | 10 C | **10.00 C** | 10 C | 10 C | 10 C | 10 C | **10.00 C** |
|  |  | 10 Co | 10 Co | 10 Co | 10 Co | **10.00 Co** | 10 Co | 10 Co | 10 Co | 10 Co | **10.00 Co** | 10 Co | 10 Co | 10 Co | 10 Co | **10.00 Co** |
| 65 | How many using statements are in WorkerFactory.cs? | 1 C | 1 C | 1 C | 1 C | **1.00 C** | 1 C | 1 C | 1 C | 1 C | **1.00 C** | 1 C | 3 C | 1 C | 1 C | **1.50 C** |
|  |  | 1 Co | 1 Co | 1 Co | 1 Co | **1.00 Co** | 1 Co | 1 Co | 1 Co | 1 Co | **1.00 Co** | 1 Co | 1 Co | 1 Co | 1 Co | **1.00 Co** |
| 66 | Which class files import the System namespace explicitly? | 4 C | 4 C | 5 C | 5 C | **4.50 C** | 8 C | 6 C | 7 C | 7 C | **7.00 C** | 6 C | 6 C | 6 C | 6 C | **6.00 C** |
|  |  | 5 Co | 5 Co | 5 Co | 5 Co | **5.00 Co** | 10 Co | 10 Co | 10 Co | 10 Co | **10.00 Co** | 10 Co | 10 Co | 10 Co | 10 Co | **10.00 Co** |
| 67 | What is the exact text of the first WATCHER TEST comment in ... | 5 C | 8 C | 7 C | 6 C | **6.50 C** | 6 C | 3 C | 6 C | 3 C | **4.50 C** | 10 C | 10 C | 10 C | 10 C | **10.00 C** |
|  |  | 5 Co | 6 Co | 6 Co | 6 Co | **5.75 Co** | 4 Co | 5 Co | 4 Co | 5 Co | **4.50 Co** | 7 Co | 7 Co | 8 Co | 8 Co | **7.50 Co** |
| 68 | How many comment lines are in WorkerA.cs? | 5 C | 2 C | 3 C | 3 C | **3.25 C** | 10 C | 10 C | 10 C | 10 C | **10.00 C** | 10 C | 10 C | 10 C | 10 C | **10.00 C** |
|  |  | 1 Co | 1 Co | 1 Co | 1 Co | **1.00 Co** | 10 Co | 10 Co | 10 Co | 10 Co | **10.00 Co** | 10 Co | 10 Co | 10 Co | 10 Co | **10.00 Co** |
| 69 | What Redis-related comments appear in WorkerB.cs? | 9 C | 9 C | 9 C | 9 C | **9.00 C** | 9 C | 8 C | 9 C | 9 C | **8.75 C** | 10 C | 9 C | 9 C | 9 C | **9.25 C** |
|  |  | 7 Co | 8 Co | 8 Co | 8 Co | **7.75 Co** | 8 Co | 8 Co | 7 Co | 8 Co | **7.75 Co** | 7 Co | 8 Co | 7 Co | 8 Co | **7.50 Co** |
| 70 | Which files contain timestamp comments? | 1 C | 1 C | 1 C | 1 C | **1.00 C** | 10 C | 10 C | 9 C | 10 C | **9.75 C** | 8 C | 9 C | 9 C | 10 C | **9.00 C** |
|  |  | 1 Co | 1 Co | 1 Co | 1 Co | **1.00 Co** | 7 Co | 7 Co | 7 Co | 7 Co | **7.00 Co** | 9 Co | 8 Co | 9 Co | 8 Co | **8.50 Co** |
| 71 | What is the last comment line in WorkerA.cs? | 2 C | 2 C | 2 C | 3 C | **2.25 C** | 10 C | 10 C | 10 C | 10 C | **10.00 C** | 10 C | 10 C | 10 C | 10 C | **10.00 C** |
|  |  | 3 Co | 2 Co | 3 Co | 2 Co | **2.50 Co** | 10 Co | 9 Co | 10 Co | 10 Co | **9.75 Co** | 10 Co | 10 Co | 10 Co | 10 Co | **10.00 Co** |
| 72 | How many classes are declared as public static? | 2 C | 3 C | 2 C | 3 C | **2.50 C** | 1 C | 1 C | 1 C | 1 C | **1.00 C** | 1 C | 1 C | 1 C | 1 C | **1.00 C** |
|  |  | 5 Co | 5 Co | 4 Co | 4 Co | **4.50 Co** | 1 Co | 1 Co | 1 Co | 1 Co | **1.00 Co** | 1 Co | 1 Co | 1 Co | 1 Co | **1.00 Co** |
| 73 | Which methods use string interpolation ($"...")? | 5 C | 5 C | 5 C | 4 C | **4.75 C** | 1 C | 1 C | 1 C | 1 C | **1.00 C** | 1 C | 1 C | 1 C | 1 C | **1.00 C** |
|  |  | 5 Co | 5 Co | 5 Co | 5 Co | **5.00 Co** | 1 Co | 1 Co | 1 Co | 1 Co | **1.00 Co** | 1 Co | 1 Co | 1 Co | 1 Co | **1.00 Co** |
| 74 | How many methods call Console.WriteLine directly? | 3 C | 3 C | 3 C | 3 C | **3.00 C** | 1 C | 1 C | 1 C | 1 C | **1.00 C** | 2 C | 2 C | 2 C | 3 C | **2.25 C** |
|  |  | 4 Co | 4 Co | 4 Co | 3 Co | **3.75 Co** | 1 Co | 1 Co | 1 Co | 1 Co | **1.00 Co** | 2 Co | 2 Co | 2 Co | 2 Co | **2.00 Co** |
| 75 | Which classes use the readonly keyword? | 10 C | 10 C | 10 C | 10 C | **10.00 C** | 10 C | 10 C | 10 C | 10 C | **10.00 C** | 10 C | 10 C | 10 C | 10 C | **10.00 C** |
|  |  | 10 Co | 10 Co | 10 Co | 10 Co | **10.00 Co** | 10 Co | 10 Co | 10 Co | 10 Co | **10.00 Co** | 10 Co | 10 Co | 10 Co | 10 Co | **10.00 Co** |
| 76 | What variable naming pattern is used for private fields? | 10 C | 9 C | 10 C | 10 C | **9.75 C** | 10 C | 10 C | 10 C | 10 C | **10.00 C** | 10 C | 10 C | 10 C | 10 C | **10.00 C** |
|  |  | 10 Co | 10 Co | 10 Co | 10 Co | **10.00 Co** | 10 Co | 10 Co | 10 Co | 10 Co | **10.00 Co** | 10 Co | 10 Co | 10 Co | 10 Co | **10.00 Co** |
| 77 | How many assignment statements are in Helper.FormatMessage? | 10 C | 10 C | 10 C | 10 C | **10.00 C** | 10 C | 10 C | 10 C | 10 C | **10.00 C** | 10 C | 10 C | 10 C | 10 C | **10.00 C** |
|  |  | 10 Co | 10 Co | 10 Co | 10 Co | **10.00 Co** | 8 Co | 8 Co | 8 Co | 8 Co | **8.00 Co** | 8 Co | 8 Co | 8 Co | 8 Co | **8.00 Co** |
| 78 | What variable name stores the formatted message in WorkerA? | 10 C | 10 C | 10 C | 10 C | **10.00 C** | 1 C | 1 C | 1 C | 1 C | **1.00 C** | 10 C | 10 C | 10 C | 10 C | **10.00 C** |
|  |  | 10 Co | 10 Co | 10 Co | 10 Co | **10.00 Co** | 1 Co | 1 Co | 1 Co | 1 Co | **1.00 Co** | 10 Co | 10 Co | 10 Co | 10 Co | **10.00 Co** |
| 79 | Which methods contain foreach loops? | 10 C | 10 C | 10 C | 10 C | **10.00 C** | 10 C | 10 C | 10 C | 10 C | **10.00 C** | 10 C | 10 C | 10 C | 10 C | **10.00 C** |
|  |  | 10 Co | 10 Co | 10 Co | 10 Co | **10.00 Co** | 10 Co | 10 Co | 10 Co | 10 Co | **10.00 Co** | 10 Co | 10 Co | 10 Co | 10 Co | **10.00 Co** |
