resource "aws_s3vectors_vector_bucket" "search" {
  vector_bucket_name = "rag-vectors"
  force_destroy      = true
}

# CloudFormation, because Terraform's own index resource has no full-text setting yet.
# Don't change an index here: AWS refuses the update. Add a new name to var.indexes instead.
resource "aws_cloudformation_stack" "index" {
  for_each = var.indexes
  name     = "rag-index-${each.key}"

  template_body = jsonencode({
    AWSTemplateFormatVersion = "2010-09-09"
    Resources = {
      Index = {
        Type = "AWS::S3Vectors::Index"
        Properties = {
          VectorBucketArn = aws_s3vectors_vector_bucket.search.vector_bucket_arn
          IndexName       = each.key
          DataType        = "float32"
          Dimension       = 1024
          DistanceMetric  = "cosine"
          MetadataConfiguration = {
            NonFilterableMetadataKeys = ["text", "title"]
            TextSearchConfigurations  = [{ MetadataKey = "text", Language = "en" }]
          }
        }
      }
    }
  })
}
