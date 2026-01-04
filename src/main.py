
import logging
import sys
import argparse
from controllerwrapper import *
logging.basicConfig(stream=sys.stderr,
                    level=logging.INFO,
                    format='%(asctime)s [%(name)s][%(levelname)s] %(message)s')
def main():
    try:
        parser = argparse.ArgumentParser(
            description="provide arguments to databricks automation project")
        parser.add_argument("--env", default='DEV', type=str,
                            help='valid values are DEV,QA and PROD')
        parser.add_argument("--rgroup", action="store_true",
                            help="deploy resource groups")
        parser.add_argument("--cgroup", action="store_true",
                            help="deploy catalog & schema groups")
        parser.add_argument("--assignuser", action="store_true",
                            help="assign user AD groups to resource and object groups")
        parser.add_argument("--assignsp", action="store_true",
                            help="assign service principals to resource and object groups")
        args = parser.parse_args()
        if args.env:
            #  Initialize the wrapper class
            access_automation = controllerwrapper(args.env)  # type: ignore
            #  call the method to create resource facing groups and assign them to the provided workspace
            if args.rgroup:
                access_automation.create_and_assign_resourcegroup()
            #  creating db groups for catalog & schemas, assign them to the provided workspace
            if args.cgroup:
                access_automation.create_and_assign_cataloggroup()
            #  call the method to add user AD groups as members to resource & catalog groups
            if args.assignuser:
                access_automation.assign_usergroups_to_resources()
            if args.assignsp:
                access_automation.assign_serviceprincipals_to_resources()
            # access_automation.testenvvariables()
        else:
            logging.info("Environment name is missing in the arguments")
    except Exception as ex:
        logging.error(
            f"Error occurred in main method with Error: {ex}")


if __name__ == "__main__":
    main()
