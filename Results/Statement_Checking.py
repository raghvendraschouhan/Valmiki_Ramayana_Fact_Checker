    import pandas as pd
    import os
    import torch
    from transformers import DistilBertTokenizer, DistilBertForSequenceClassification

    class RamayanaFactChecker:
        def __init__(self, model_path="C:\\Users\\Asus\\OneDrive\\Desktop\\Valmiki ramayana\\distilbert_model"):
            # Initialize model and tokenizer
            self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
            print(f"Using device: {self.device}")
            
            # Load local model and tokenizer
            print("Loading model and tokenizer...")
            self.tokenizer = DistilBertTokenizer.from_pretrained(model_path)
            self.model = DistilBertForSequenceClassification.from_pretrained(model_path).to(self.device)
            self.model.eval()
            
            self.statements_data = {
                'Statement': [
                    'Rama is the eldest son of King Dasharatha.',
                    'Sita was discovered by King Janaka in a furrow during ploughing and was later adopted by him.',
                    'Lakshmana, Rama\'s devoted younger brother, accompanied him into exile.',
                    'Bharata, another brother of Rama, revered him and ruled as regent in his absence.',
                    'Hanuman was the best minister of Sugreeva.',
                    'Ravana, the demon king of Lanka, abducted Sita, setting in motion the events of the epic.',
                    'On seeing Hanuman, Sita lost her consciousness for a long time.',
                    'Nila, a general of the monkey army, was rendered unconscious by a mystic arrow shot by Ravana.',
                    'Nala constructed a bridge for Rama to cross over to Lanka.',
                    'The sage Vishwamitra mentored Rama during his early life, imparting knowledge of warfare and ritual.',
                    'Sita herself built the bridge to Lanka with the help of the monkey army.',
                    'Lakshmana was a disciple of Ravana and learned warfare techniques from him.',
                    'Bharata was originally from Lanka and was later adopted by King Dasharatha.',
                    'After meeting Sita, Hanuman lost his ability to speak entirely.',
                    'Ravana is depicted solely as a peaceful poet who never engaged in any battles.',
                    'Rama\'s exile lasted only one year rather than the traditionally recounted fourteen years.',
                    'Sita and Rama were married in Lanka with Ravana acting as the priest for their wedding.',
                    'Lakshmana is not mentioned at all in the Valmiki Ramayana.',
                    'Bharata built a grand palace in Lanka following Rama\'s victory over Ravana.',
                    'Hanuman was the son of Ravana.'
                ],
                'Truth': [
                    'TRUE',
                    'TRUE',
                    'TRUE',
                    'TRUE',
                    'TRUE',
                    'TRUE',
                    'FALSE',
                    'FALSE',
                    'TRUE',
                    'TRUE',
                    'FALSE',
                    'FALSE',
                    'FALSE',
                    'FALSE',
                    'FALSE',
                    'FALSE',
                    'FALSE',
                    'FALSE',
                    'FALSE',
                    'FALSE'
                ],
                'Reference': [
                    'Bala Kanda, Chapter 18, Verse 10',
                    'Bala Kanda, Chapter 66, Verses 13-15',
                    'Ayodhya Kanda, Chapter 31, Verses 1-2',
                    'Ayodhya Kanda, Chapter 115, Verses 1-20',
                    'Kishkindha Kanda, Chapter 5, Verse 12',
                    'Aranya Kanda, Chapter 47-49',
                    'Sundara Kanda, Chapter 34',
                    'Yuddha Kanda, Chapter 40-42',
                    'Yuddha Kanda, Chapter 22, Verses 45-70',
                    'Bala Kanda, Chapters 17-30',
                    'Yuddha Kanda, Chapter 22',
                    'Bala Kanda, Chapter 18-19',
                    'Ayodhya Kanda, Chapter 1',
                    'Sundara Kanda, Chapter 33',
                    'Lanka Kanda, Chapter 10',
                    'Ayodhya Kanda, Chapter 20',
                    'Bala Kanda, Chapter 73',
                    'Entire Ramayana',
                    'Yuddha Kanda, Chapter 128',
                    'Kishkindha Kanda, Chapter 1'
                ]
            }

        def predict_statement(self, statement: str):
            """Predict if a statement is TRUE or FALSE using the local DistilBERT model"""
            # Tokenize input
            inputs = self.tokenizer(
                statement,
                padding=True,
                truncation=True,
                max_length=512,
                return_tensors="pt"
            ).to(self.device)
            
            # Get prediction
            with torch.no_grad():
                outputs = self.model(**inputs)
                probabilities = torch.softmax(outputs.logits, dim=1)
                prediction = torch.argmax(probabilities, dim=1)
                confidence = float(probabilities[0][prediction[0]])
                
            return "TRUE" if prediction.item() == 1 else "FALSE", confidence

        def validate_statements(self):
            """Validate all statements using the model"""
            results = []
            
            for idx, statement in enumerate(self.statements_data['Statement'], 1):
                # Get model prediction and confidence
                predicted_truth, confidence = self.predict_statement(statement)
                
                # Compare with ground truth
                actual_truth = self.statements_data['Truth'][idx-1]
                reference = self.statements_data['Reference'][idx-1]
                
                results.append({
                    'ID': idx,
                    'Statement': statement,
                    'Predicted': predicted_truth,
                    'Confidence': f"{confidence*100:.2f}%",
                    'Actual': actual_truth,
                    'Matches': predicted_truth == actual_truth,
                    'Reference': reference
                })
            
            return pd.DataFrame(results)

        def create_validation_table(self):
            """Create a pandas DataFrame with the validation results"""
            df = pd.DataFrame(self.statements_data)
            return df

        def export_to_excel(self, output_path='ramayana_validation.xlsx'):
            """Export the validation results to an Excel file"""
            df = self.validate_statements()
            absolute_path = os.path.abspath(output_path)
            df.to_excel(absolute_path, index=False)
            return f"Results exported to {absolute_path}"

    def main():
        try:
            print("Initializing Ramayana Fact Checker...")
            checker = RamayanaFactChecker()
            
            print("\nValidating statements...")
            results_df = checker.validate_statements()
            
            # Calculate accuracy
            accuracy = (results_df['Matches'].sum() / len(results_df)) * 100
            
            # Display results
            print("\nValidation Results:")
            print(results_df.to_string())
            print(f"\nModel Accuracy: {accuracy:.2f}%")
            
            # Export to Excel
            output_file = 'ramayana_validation.xlsx'
            result = checker.export_to_excel(output_file)
            print(f"\n{result}")
            
        except Exception as e:
            print(f"An error occurred: {str(e)}")
            raise e

    if __name__ == "__main__":
        main()