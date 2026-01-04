
import core.account_auth as DbAuth
class accountUsers:
    def get_account_users(self):
        try:
            print("before executing the code:")
            #
            # a = AccountClient(profile="BFSACCOUNT")
            auth = DbAuth.DatabricksAuth('13e0996d-0a2e-4d9b-9e0a-efa7e5f95526', 'dosefb2307a26f8afdefb9760bd7e8b61802', '7765db39-87cc-4b48-bd53-aceb85c544c5', '')
            #
            # print(f"Successfully authenticated with account level access: {auth.access_token}")
            '''if auth.access_token != 'NONE':
                wss = auth.workspaces.list()
                for workspace in wss:
                    print(f"workspace {workspace.workspace_name} was created at {
                        workspace.creation_time}")
            else:
                print("authentication failed")'''
            auth.list_groups()
        except Exception as ex:
            # handle all exceptions
            print(f"An error occurred : {ex}")
